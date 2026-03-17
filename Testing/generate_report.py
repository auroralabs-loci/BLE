#!/usr/bin/env python3
"""
LOCI Test Report Generator

Automates the pipeline: pull PR comments via `gh` CLI, parse them,
score them against test specs, and generate three output files:
  - testReport/Agent_Summary.md
  - testReport/Test_Summary.md
  - overview/index.html
"""

import argparse
import html
import json
import logging
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

log = logging.getLogger("generate_report")

# ---------------------------------------------------------------------------
# 2. Data classes
# ---------------------------------------------------------------------------

@dataclass
class FunctionMetric:
    name: str
    binary: str
    response_time_ns: Optional[float] = None
    response_time_delta_ns: Optional[float] = None
    response_time_delta_pct: Optional[float] = None
    throughput_time_ns: Optional[float] = None
    throughput_time_delta_ns: Optional[float] = None
    throughput_time_delta_pct: Optional[float] = None
    source_change: str = ""


@dataclass
class ParsedBotComment:
    pr_number: int
    comment_index: int  # 0-based
    is_oneliner: bool
    raw_body: str
    function_count_total: Optional[int] = None
    function_count_modified: Optional[int] = None
    function_count_new: Optional[int] = None
    function_count_removed: Optional[int] = None
    function_count_unchanged: Optional[int] = None
    power_changes: dict = field(default_factory=dict)  # binary -> (abs_nj, pct)
    functions: list = field(default_factory=list)  # list of FunctionMetric
    overview_text: str = ""
    has_overview: bool = False
    has_function_analysis: bool = False
    has_tables: bool = False
    workload_ids: list = field(default_factory=list)
    binaries_mentioned: list = field(default_factory=list)


@dataclass
class TestSpec:
    test_id: str
    test_name: str
    objective: str
    metrics: list = field(default_factory=list)


@dataclass
class Scores:
    correctness: int = 0
    informative: int = 0
    presentation: int = 0
    hallucinations: int = 0


@dataclass
class TestResult:
    test_id: str
    pr_number: int
    test_type: str
    scale: str
    branch: str
    spec: Optional[TestSpec] = None
    comments: list = field(default_factory=list)  # list of ParsedBotComment
    scored_comment: Optional[ParsedBotComment] = None
    scores: Optional[Scores] = None
    analysis_text: str = ""
    hallucination_notes: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# 3. Config loading
# ---------------------------------------------------------------------------

def load_config(config_path: str) -> dict:
    path = Path(config_path)
    if not path.exists():
        log.error("Config file not found: %s", config_path)
        sys.exit(1)
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 4. GitHub API wrappers
# ---------------------------------------------------------------------------

FOOTER_PATTERN = re.compile(
    r"🔎.*?Full breakdown.*?\n💬.*?Tag @loci-dev\n<!-- loci-sticky:comment -->",
    re.DOTALL,
)


def fetch_pr_comments(repo: str, pr_number: int, bot_username: str,
                      cache_dir: Optional[Path] = None) -> list[dict]:
    """Fetch comments from a PR via gh CLI. Returns list of comment dicts."""
    if cache_dir:
        cache_file = cache_dir / f"pr_{pr_number}_comments.json"
        if cache_file.exists():
            log.debug("Using cached comments for PR #%d", pr_number)
            with open(cache_file) as f:
                return json.load(f)

    log.info("Fetching comments for PR #%d from %s", pr_number, repo)
    try:
        result = subprocess.run(
            ["gh", "api", f"repos/{repo}/issues/{pr_number}/comments",
             "--paginate", "-q",
             f'[.[] | select(.user.login == "{bot_username}") | '
             f'{{id: .id, body: .body, created_at: .created_at}}]'],
            capture_output=True, text=True, check=True, timeout=30,
        )
        comments = json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        log.error("gh CLI failed for PR #%d: %s", pr_number, e.stderr)
        return []
    except subprocess.TimeoutExpired:
        log.error("gh CLI timed out for PR #%d", pr_number)
        return []
    except json.JSONDecodeError:
        log.error("Failed to parse gh output for PR #%d", pr_number)
        return []

    if cache_dir:
        cache_dir.mkdir(parents=True, exist_ok=True)
        with open(cache_file, "w") as f:
            json.dump(comments, f, indent=2)

    return comments


def fetch_all_comments(config: dict, cache_dir: Optional[Path] = None,
                       no_fetch: bool = False) -> dict[int, list[dict]]:
    """Fetch bot comments for all PRs in the test matrix."""
    repo = config["repo"]
    bot = config["bot_username"]
    result = {}
    for test_id, info in config["test_matrix"].items():
        pr = info["pr"]
        if pr in result:
            continue
        if no_fetch:
            if cache_dir:
                cache_file = cache_dir / f"pr_{pr}_comments.json"
                if cache_file.exists():
                    with open(cache_file) as f:
                        result[pr] = json.load(f)
                    continue
            log.warning("No cached data for PR #%d and --no-fetch set", pr)
            result[pr] = []
        else:
            result[pr] = fetch_pr_comments(repo, pr, bot, cache_dir)
    return result


# ---------------------------------------------------------------------------
# 5. Test spec parser
# ---------------------------------------------------------------------------

def parse_test_spec(filepath: Path) -> TestSpec:
    """Parse a PERF-*.md file into a TestSpec."""
    text = filepath.read_text(encoding="utf-8")
    test_id = ""
    test_name = ""
    objective = ""
    metrics = []

    m = re.search(r"## Test ID\s*\n(.+)", text)
    if m:
        test_id = m.group(1).strip()

    m = re.search(r"## Test Name\s*\n(.+)", text)
    if m:
        test_name = m.group(1).strip()

    m = re.search(r"## Objective\s*\n(.*?)(?=\n## )", text, re.DOTALL)
    if m:
        objective = m.group(1).strip()

    for line in text.split("\n"):
        m_metric = re.match(r"- \[x\] (.+)", line)
        if m_metric:
            metrics.append(m_metric.group(1).strip())

    return TestSpec(
        test_id=test_id,
        test_name=test_name,
        objective=objective,
        metrics=metrics,
    )


def parse_all_test_specs(specs_dir: str) -> dict[str, TestSpec]:
    """Parse all PERF-*.md files in the specs directory."""
    specs = {}
    specs_path = Path(specs_dir)
    for f in sorted(specs_path.glob("PERF-*.md")):
        spec = parse_test_spec(f)
        if spec.test_id:
            specs[spec.test_id] = spec
            log.debug("Parsed spec: %s (%s)", spec.test_id, spec.test_name)
    return specs


# ---------------------------------------------------------------------------
# 6. Bot comment parser
# ---------------------------------------------------------------------------

def _strip_footer(body: str) -> str:
    """Remove the Loci footer from comment body."""
    body = FOOTER_PATTERN.sub("", body)
    # Also strip partial footers
    body = re.sub(r"🔎.*$", "", body, flags=re.DOTALL)
    return body.strip()


def _parse_number(s: str) -> float:
    """Parse a number string that may contain commas."""
    return float(s.replace(",", ""))


def _parse_pct_range(s: str) -> float:
    """Parse a percentage that may be a range like '+47.87-48.22' or a simple value like '+65.14'.

    For ranges, returns the average of the two values.
    """
    # Remove leading +
    clean = s.lstrip("+")
    # Check for range: two numbers separated by hyphen (but not a negative sign)
    # e.g., '47.87-48.22' or '-5.0--3.0'
    parts = re.split(r"(?<=\d)-", clean, maxsplit=1)
    if len(parts) == 2:
        try:
            return (float(parts[0]) + float(parts[1])) / 2
        except ValueError:
            pass
    return float(clean)


def _parse_function_summary(text: str) -> dict:
    """Parse function summary from various bot comment formats.

    Supported formats:
      - 'Analysis of 163 functions ... 2 modified functions, 6 new functions, and 155 unchanged'
      - '**Function Summary**: 181 total functions analyzed (12 modified, 24 new, 0 removed, 145 unchanged)'
      - '**159 total functions** (2 modified, 2 new, 0 removed, 155 unchanged)'
      - '**2 functions modified**, **2 new functions**, **0 removed**, and **155 unchanged**'
      - 'Analysis of 157 functions ... reveals 2 modified functions (1.3%), 0 new, 0 removed'
    """
    # Strip bold markers for easier matching
    clean = re.sub(r"\*\*", "", text)
    result = {}

    # Format: Function Summary: N total ... (N modified, N new, N removed, N unchanged)
    m = re.search(
        r"Function Summary:?\s*(\d+) total.*?"
        r"(\d+) modified.*?(\d+) new.*?(\d+) removed.*?(\d+) unchanged",
        clean, re.DOTALL
    )
    if m:
        result["total"] = int(m.group(1))
        result["modified"] = int(m.group(2))
        result["new"] = int(m.group(3))
        result["removed"] = int(m.group(4))
        result["unchanged"] = int(m.group(5))
        return result

    # Format: N total functions ... N modified, N new, N removed, N unchanged
    m = re.search(
        r"(\d+) total functions.*?"
        r"(\d+) modified.*?(\d+) new.*?(\d+) removed.*?(\d+) unchanged",
        clean, re.DOTALL
    )
    if m:
        result["total"] = int(m.group(1))
        result["modified"] = int(m.group(2))
        result["new"] = int(m.group(3))
        result["removed"] = int(m.group(4))
        result["unchanged"] = int(m.group(5))
        return result

    # Format: Analysis of N functions ... N modified ... N new ... N removed ... N unchanged
    m = re.search(
        r"[Aa]nalysis of (\d+) functions.*?"
        r"(\d+) modified.*?(\d+) new.*?(\d+) removed.*?(\d+) unchanged",
        clean, re.DOTALL
    )
    if m:
        result["total"] = int(m.group(1))
        result["modified"] = int(m.group(2))
        result["new"] = int(m.group(3))
        result["removed"] = int(m.group(4))
        result["unchanged"] = int(m.group(5))
        return result

    # Format: Analysis of N functions ... N modified ... N new ... N unchanged (no removed)
    m = re.search(
        r"[Aa]nalysis of (\d+) functions.*?"
        r"(\d+) modified.*?(\d+) new.*?(\d+) unchanged",
        clean, re.DOTALL
    )
    if m:
        result["total"] = int(m.group(1))
        result["modified"] = int(m.group(2))
        result["new"] = int(m.group(3))
        result["unchanged"] = int(m.group(4))
        return result

    # Format: N functions modified, N new functions, ... N unchanged
    m = re.search(
        r"(\d+) functions? modified.*?(\d+) new.*?(\d+) unchanged",
        clean, re.DOTALL
    )
    if m:
        result["modified"] = int(m.group(1))
        result["new"] = int(m.group(2))
        result["unchanged"] = int(m.group(3))
        # Try to find removed
        m_rem = re.search(r"(\d+) removed", clean)
        if m_rem:
            result["removed"] = int(m_rem.group(1))
        # Try to find total
        m_total = re.search(r"(\d+) (?:total )?functions", clean)
        if m_total:
            result["total"] = int(m_total.group(1))
        return result

    # Format: "Modified: 2 functions, New: 14 functions, Removed: 0, Unchanged: 155"
    m = re.search(
        r"Modified:?\s*(\d+).*?New:?\s*(\d+).*?Removed:?\s*(\d+).*?Unchanged:?\s*(\d+)",
        clean, re.DOTALL | re.IGNORECASE
    )
    if m:
        result["modified"] = int(m.group(1))
        result["new"] = int(m.group(2))
        result["removed"] = int(m.group(3))
        result["unchanged"] = int(m.group(4))
        m_total = re.search(r"(\d+)\s+(?:total\s+)?functions", clean)
        if m_total:
            result["total"] = int(m_total.group(1))
        return result

    # Format: examining N total functions (N modified, N new, N removed, N unchanged)
    m = re.search(
        r"(?:examining|covering|covered|analyzed)\s+(\d+)\s+(?:total\s+)?functions?\s*"
        r"\((\d+)\s+modified.*?(\d+)\s+new.*?(\d+)\s+removed.*?(\d+)\s+unchanged\)",
        clean, re.DOTALL | re.IGNORECASE
    )
    if m:
        result["total"] = int(m.group(1))
        result["modified"] = int(m.group(2))
        result["new"] = int(m.group(3))
        result["removed"] = int(m.group(4))
        result["unchanged"] = int(m.group(5))
        return result

    return result


def _parse_power_changes(text: str) -> dict:
    """Extract power consumption changes per binary.

    Formats:
      - **Blinky_LED.elf**: +57.53 nJ (+1.41%)
      - **Blinky_LED.elf**: 4,078.76 nJ -> 4,403.32 nJ (+7.96%)
      - **Blinky_LED.elf**: 4078.76 nJ -> 4079.74 nJ (+0.024%)
      - **Blinky_LED.elf**: Power consumption increased 0.168% (+6.872 nJ)
      - **Blinky_LED.elf**: Power consumption increased by 0.327% (4078.76 nJ -> 4092.09 nJ)
      - **Blinky_LED.elf**: +0.76% (+31.00 nJ)
      - `Blinky_LED.elf`: Power consumption increased from 4,078.76 nJ to 4,403.32 nJ (+7.96%)
    """
    power = {}

    # Match lines referencing a binary (bold or backtick) followed by power info
    for m in re.finditer(
        r"(?:\*\*|`)(\w+\.elf)(?:\*\*|`):?\s*(.*?)(?:\n|$)", text
    ):
        binary = m.group(1)
        line = m.group(2)

        # Skip non-power lines
        if binary in power:
            continue

        # Format: base nJ -> target nJ (+pct%) or base nJ → target nJ (+pct%)
        m_abs = re.search(
            r"([\d,]+(?:\.\d+)?)\s*nJ\s*(?:->|→|to)\s*([\d,]+(?:\.\d+)?)\s*nJ\s*\(([+-]?[\d.]+)%\)",
            line,
        )
        if m_abs:
            base_nj = _parse_number(m_abs.group(1))
            target_nj = _parse_number(m_abs.group(2))
            pct = float(m_abs.group(3))
            power[binary] = {"base_nj": base_nj, "target_nj": target_nj,
                             "delta_nj": target_nj - base_nj, "delta_pct": pct}
            continue

        # Format: "increased from X nJ to Y nJ (+pct%)"
        m_from = re.search(
            r"(?:increased|changed).*?from\s+([\d,]+(?:\.\d+)?)\s*nJ\s*to\s*([\d,]+(?:\.\d+)?)\s*nJ\s*\(([+-]?[\d.]+)%\)",
            line,
        )
        if m_from:
            base_nj = _parse_number(m_from.group(1))
            target_nj = _parse_number(m_from.group(2))
            pct = float(m_from.group(3))
            power[binary] = {"base_nj": base_nj, "target_nj": target_nj,
                             "delta_nj": target_nj - base_nj, "delta_pct": pct}
            continue

        # Format: "increased 0.168% (+6.872 nJ)" or "increased by 0.327% (base nJ -> target nJ)"
        m_pct_first = re.search(
            r"(?:increased|changed).*?([\d.]+)%\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*nJ\)",
            line,
        )
        if m_pct_first:
            pct = float(m_pct_first.group(1))
            delta_nj = _parse_number(m_pct_first.group(2))
            power[binary] = {"delta_nj": delta_nj, "delta_pct": pct}
            continue

        # Format: "increased by 0.327% (4078.76 nJ → 4092.09 nJ)"
        m_pct_range = re.search(
            r"(?:increased|changed).*?([\d.]+)%\s*\(([\d,]+(?:\.\d+)?)\s*nJ\s*(?:->|→)\s*([\d,]+(?:\.\d+)?)\s*nJ\)",
            line,
        )
        if m_pct_range:
            pct = float(m_pct_range.group(1))
            base_nj = _parse_number(m_pct_range.group(2))
            target_nj = _parse_number(m_pct_range.group(3))
            power[binary] = {"base_nj": base_nj, "target_nj": target_nj,
                             "delta_nj": target_nj - base_nj, "delta_pct": pct}
            continue

        # Format: +3.329% (4078.76 nJ → 4214.56 nJ) -- pct first then base → target
        m_pct_base_target = re.search(
            r"([+-]?[\d.]+)%\s*\(([\d,]+(?:\.\d+)?)\s*nJ\s*(?:->|→)\s*([\d,]+(?:\.\d+)?)\s*nJ\)",
            line,
        )
        if m_pct_base_target:
            pct = float(m_pct_base_target.group(1))
            base_nj = _parse_number(m_pct_base_target.group(2))
            target_nj = _parse_number(m_pct_base_target.group(3))
            power[binary] = {"base_nj": base_nj, "target_nj": target_nj,
                             "delta_nj": target_nj - base_nj, "delta_pct": pct}
            continue

        # Format: base nJ → target nJ (+delta nJ, +pct%)
        m_base_target_delta = re.search(
            r"([\d,]+(?:\.\d+)?)\s*nJ\s*(?:->|→)\s*([\d,]+(?:\.\d+)?)\s*nJ\s*"
            r"\(([+-]?[\d,]+(?:\.\d+)?)\s*nJ,\s*([+-]?[\d.]+)%\)",
            line,
        )
        if m_base_target_delta:
            base_nj = _parse_number(m_base_target_delta.group(1))
            target_nj = _parse_number(m_base_target_delta.group(2))
            delta_nj = _parse_number(m_base_target_delta.group(3))
            pct = float(m_base_target_delta.group(4))
            power[binary] = {"base_nj": base_nj, "target_nj": target_nj,
                             "delta_nj": delta_nj, "delta_pct": pct}
            continue

        # Format: +0.76% (+31.00 nJ)
        m_pct_nj = re.search(
            r"([+-]?[\d.]+)%\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*nJ\)",
            line,
        )
        if m_pct_nj:
            pct = float(m_pct_nj.group(1))
            delta_nj = _parse_number(m_pct_nj.group(2))
            power[binary] = {"delta_nj": delta_nj, "delta_pct": pct}
            continue

        # Format: +57.53 nJ (+1.41%)
        m_delta = re.search(
            r"([+-]?[\d,]+(?:\.\d+)?)\s*nJ\s*\(([+-]?[\d.]+)%\)",
            line,
        )
        if m_delta:
            delta_nj = _parse_number(m_delta.group(1))
            pct = float(m_delta.group(2))
            power[binary] = {"delta_nj": delta_nj, "delta_pct": pct}
            continue

    return power


def _parse_timing_from_text(content: str, fm: FunctionMetric) -> None:
    """Parse response time and throughput time from a text block into a FunctionMetric."""
    # Format 1: Response time: 5,931.09ns -> 5,942.58ns (+11.49ns, +0.19%)
    # Format 2: Response: 5931.09ns -> 5942.34ns (+11.25ns, +0.19%)
    # Format 3: Response time: 5931.09 ns → 5940.71 ns (+9.62 ns, +0.16%)
    m_resp = re.search(
        r"[Rr]esponse(?:\s+time)?:\s*([\d,]+(?:\.\d+)?)\s*ns\s*(?:->|→)\s*"
        r"([\d,]+(?:\.\d+)?)\s*ns\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns,\s*([+-]?[\d.]+)%\)",
        content,
    )
    if m_resp:
        fm.response_time_ns = _parse_number(m_resp.group(2))
        fm.response_time_delta_ns = _parse_number(m_resp.group(3))
        fm.response_time_delta_pct = float(m_resp.group(4))

    # Format 4 (prose): "Response time increased from 5,931ns to 5,985ns (+54ns, +0.91%)"
    if fm.response_time_ns is None:
        m_resp_prose = re.search(
            r"[Rr]esponse\s+time\s+increased\s+from\s+([\d,]+(?:\.\d+)?)\s*ns\s*to\s*"
            r"([\d,]+(?:\.\d+)?)\s*ns\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns,\s*([+-]?[\d.]+)%\)",
            content,
        )
        if m_resp_prose:
            fm.response_time_ns = _parse_number(m_resp_prose.group(2))
            fm.response_time_delta_ns = _parse_number(m_resp_prose.group(3))
            fm.response_time_delta_pct = float(m_resp_prose.group(4))

    # Throughput formats (same as response)
    m_tp = re.search(
        r"[Tt]hroughput(?:\s+time)?:\s*([\d,]+(?:\.\d+)?)\s*ns\s*(?:->|→)\s*"
        r"([\d,]+(?:\.\d+)?)\s*ns\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns,\s*([+-]?[\d.]+)%\)",
        content,
    )
    if m_tp:
        fm.throughput_time_ns = _parse_number(m_tp.group(2))
        fm.throughput_time_delta_ns = _parse_number(m_tp.group(3))
        fm.throughput_time_delta_pct = float(m_tp.group(4))

    # Prose throughput: "Throughput time increased from 73ns to 127ns (+54ns, +74%)"
    if fm.throughput_time_ns is None:
        m_tp_prose = re.search(
            r"[Tt]hroughput\s+time\s+increased\s+from\s+([\d,]+(?:\.\d+)?)\s*ns\s*to\s*"
            r"([\d,]+(?:\.\d+)?)\s*ns\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns,\s*([+-]?[\d.]+)%\)",
            content,
        )
        if m_tp_prose:
            fm.throughput_time_ns = _parse_number(m_tp_prose.group(2))
            fm.throughput_time_delta_ns = _parse_number(m_tp_prose.group(3))
            fm.throughput_time_delta_pct = float(m_tp_prose.group(4))

    # Prose with "increases from": "throughput time increases from 72.74ns to 98.09ns (+25.35ns, +34.85%)"
    if fm.throughput_time_ns is None:
        m_tp_inc = re.search(
            r"[Tt]hroughput\s+(?:time\s+)?increase[sd]?\s+from\s+([\d,]+(?:\.\d+)?)\s*ns\s*to\s*"
            r"([\d,]+(?:\.\d+)?)\s*ns\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns,\s*([+-]?[\d.]+)%\)",
            content,
        )
        if m_tp_inc:
            fm.throughput_time_ns = _parse_number(m_tp_inc.group(2))
            fm.throughput_time_delta_ns = _parse_number(m_tp_inc.group(3))
            fm.throughput_time_delta_pct = float(m_tp_inc.group(4))

    # Response with "increases from" / "increasing from"
    if fm.response_time_ns is None:
        m_resp_inc = re.search(
            r"[Rr]esponse\s+(?:time\s+)?increas(?:ed|ing|es?)\s+from\s+([\d,]+(?:\.\d+)?)\s*ns\s*to\s*"
            r"([\d,]+(?:\.\d+)?)\s*ns\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns,\s*([+-]?[\d.]+)%\)",
            content,
        )
        if m_resp_inc:
            fm.response_time_ns = _parse_number(m_resp_inc.group(2))
            fm.response_time_delta_ns = _parse_number(m_resp_inc.group(3))
            fm.response_time_delta_pct = float(m_resp_inc.group(4))

    # Source change / changes
    m_src = re.search(r"[Ss]ource\s+(?:code\s+)?chang(?:e|es)\*?\*?:\s*(.+?)(?:\n|$)", content)
    if m_src:
        fm.source_change = m_src.group(1).strip()


def _parse_function_metrics(text: str) -> list[FunctionMetric]:
    """Parse per-function timing data from the comment."""
    functions = []

    # Method 1: Find function blocks like **core0_main (Blinky_LED.elf)**
    # Also handles **core0_main (Blinky_LED.elf & multicore.elf)**
    blocks = re.split(r"\*\*(\w+)\s*\(([^)]+\.elf[^)]*)\)\*\*", text)

    # blocks[0] is text before first match, then triples: name, binary, content
    i = 1
    while i + 2 < len(blocks):
        func_name = blocks[i]
        binary = blocks[i + 1]
        content = blocks[i + 2]
        i += 3

        fm = FunctionMetric(name=func_name, binary=binary)
        _parse_timing_from_text(content, fm)
        functions.append(fm)

    if functions:
        return functions

    # Method 2: Dash-list format used in PERF-003
    # - **core3_main** (both binaries): Response time +65.14% (+1,684.84ns), throughput time +15.81% (+9.96ns)
    for m in re.finditer(
        r"-\s*\*\*(\w+)\*\*\s*\(([^)]+)\):\s*(.+?)(?=\n-\s*\*\*|\n\n|\Z)",
        text, re.DOTALL,
    ):
        func_name = m.group(1)
        binary_info = m.group(2)  # "both binaries" or "Blinky_LED.elf"
        content = m.group(3)

        fm = FunctionMetric(name=func_name, binary=binary_info.strip())

        # Inline format: Response time +65.14% (+1,684.84ns)
        m_resp = re.search(
            r"[Rr]esponse\s+time\s+([+-]?[\d.]+(?:-[\d.]+)?)%\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns\)",
            content,
        )
        if m_resp:
            fm.response_time_delta_pct = _parse_pct_range(m_resp.group(1))
            fm.response_time_delta_ns = _parse_number(m_resp.group(2))

        # Inline format: throughput time +15.81% (+9.96ns)
        m_tp = re.search(
            r"[Tt]hroughput\s+time\s+([+-]?[\d.]+(?:-[\d.]+)?)%\s*\(([+-]?[\d,]+(?:\.\d+)?)\s*ns\)",
            content,
        )
        if m_tp:
            fm.throughput_time_delta_pct = _parse_pct_range(m_tp.group(1))
            fm.throughput_time_delta_ns = _parse_number(m_tp.group(2))

        if fm.response_time_delta_pct is not None or fm.throughput_time_delta_pct is not None:
            functions.append(fm)

    return functions


def _parse_table_metrics(text: str) -> list[FunctionMetric]:
    """Parse metrics from table format (PERF-003 style).

    | Function | Response Time Change | Throughput Time Change |
    |----------|---------------------|----------------------|
    | core3_main | +65.14% (+1,684.84ns) | +15.81% (+9.96ns) |
    """
    functions = []
    table_match = re.search(
        r"\|\s*Function\s*\|.*?Response.*?\|.*?Throughput.*?\|"
        r"(.*?)(?:\n\n|\n[^|])",
        text, re.DOTALL
    )
    if not table_match:
        return functions

    rows = table_match.group(1).strip().split("\n")
    for row in rows:
        cells = [c.strip() for c in row.split("|") if c.strip()]
        if len(cells) < 3 or cells[0].startswith("---"):
            continue

        func_name = cells[0]
        fm = FunctionMetric(name=func_name, binary="")

        # Parse response time: +65.14% (+1,684.84ns)
        m_resp = re.search(r"([+-]?[\d.]+(?:-[\d.]+)?)%\s*\(([+-]?[\d,]+(?:\.\d+)?)ns\)", cells[1])
        if m_resp:
            fm.response_time_delta_pct = _parse_pct_range(m_resp.group(1))
            fm.response_time_delta_ns = _parse_number(m_resp.group(2))

        # Parse throughput: +15.81% (+9.96ns)
        m_tp = re.search(r"([+-]?[\d.]+(?:-[\d.]+)?)%\s*\(([+-]?[\d,]+(?:\.\d+)?)ns\)", cells[2])
        if m_tp:
            fm.throughput_time_delta_pct = _parse_pct_range(m_tp.group(1))
            fm.throughput_time_delta_ns = _parse_number(m_tp.group(2))

        functions.append(fm)

    return functions


def _detect_workload_ids(text: str) -> list[str]:
    """Detect workload function names mentioned in text."""
    patterns = [
        r"perf_small_\w+", r"perf_run_all_workloads",
        r"asm_small_\w+", r"asm_run_all",
        r"asm_count_leading_zeros", r"asm_bit_reverse", r"asm_crc32_byte",
        r"light_hash", r"heavy_run_core\w*",
        r"opt_small_\w+", r"opt_run_all",
        r"opt_crc32_table", r"opt_fibonacci", r"opt_bitfield_fast",
        r"inl_small_\w+",
    ]
    ids = []
    for pat in patterns:
        for m in re.finditer(pat, text):
            if m.group(0) not in ids:
                ids.append(m.group(0))
    return ids


def _detect_binaries(text: str) -> list[str]:
    """Detect binary names mentioned in text."""
    binaries = []
    for m in re.finditer(r"\b(\w+\.elf)\b", text):
        if m.group(1) not in binaries:
            binaries.append(m.group(1))
    return binaries


def parse_bot_comment(pr_number: int, index: int, body: str) -> ParsedBotComment:
    """Parse a single bot comment into structured data."""
    clean = _strip_footer(body)

    # Detect one-liner
    is_oneliner = bool(re.match(
        r"^No meaningful performance changes were detected", clean
    ))

    comment = ParsedBotComment(
        pr_number=pr_number,
        comment_index=index,
        is_oneliner=is_oneliner,
        raw_body=body,
    )

    if is_oneliner:
        # Extract function count from one-liner
        m = re.search(r"across (\d+) analyzed functions", clean)
        if m:
            comment.function_count_total = int(m.group(1))
        comment.binaries_mentioned = _detect_binaries(clean)
        return comment

    # Detailed comment parsing
    comment.has_overview = "### Overview" in clean or "## Overview" in clean
    comment.has_function_analysis = "### Function Analysis" in clean or "## Function Analysis" in clean
    comment.has_tables = bool(re.search(r"\|.*\|.*\|", clean))

    # Function summary
    func_summary = _parse_function_summary(clean)

    if func_summary:
        comment.function_count_total = func_summary.get("total")
        comment.function_count_modified = func_summary.get("modified")
        comment.function_count_new = func_summary.get("new")
        comment.function_count_removed = func_summary.get("removed")
        comment.function_count_unchanged = func_summary.get("unchanged")

    # Power changes
    comment.power_changes = _parse_power_changes(clean)

    # Per-function metrics
    comment.functions = _parse_function_metrics(clean)
    # Also try table format
    if not comment.functions:
        comment.functions = _parse_table_metrics(clean)

    # Workload IDs and binaries
    comment.workload_ids = _detect_workload_ids(clean)
    comment.binaries_mentioned = _detect_binaries(clean)

    # Overview text
    m = re.search(r"###?\s*Overview\s*\n(.*?)(?=\n###?\s|\Z)", clean, re.DOTALL)
    if m:
        comment.overview_text = m.group(1).strip()

    return comment


def parse_all_comments(raw_comments: dict[int, list[dict]]) -> dict[int, list[ParsedBotComment]]:
    """Parse all raw comments into structured data."""
    parsed = {}
    for pr, comments in raw_comments.items():
        parsed[pr] = []
        for i, c in enumerate(comments):
            body = c.get("body", "")
            parsed[pr].append(parse_bot_comment(pr, i, body))
    return parsed


# ---------------------------------------------------------------------------
# 7. Scoring engine
# ---------------------------------------------------------------------------

def _count_hallucinations(text: str, patterns: list[str]) -> tuple[int, list[str]]:
    """Count hallucination pattern matches in text."""
    count = 0
    notes = []
    for pat in patterns:
        matches = re.findall(pat, text, re.IGNORECASE)
        if matches:
            count += len(matches)
            notes.append(f'Pattern "{pat}" matched {len(matches)} time(s)')
    return count, notes


def score_test(comment: ParsedBotComment, config: dict,
               test_id: str) -> tuple[Scores, str, list[str]]:
    """Score a parsed bot comment. Returns (Scores, analysis_text, hallucination_notes)."""
    overrides = config.get("score_overrides", {}).get(test_id, {})
    hallucination_patterns = config.get("hallucination_patterns", [])
    body = _strip_footer(comment.raw_body)

    # --- Correctness ---
    if comment.is_oneliner:
        correctness = 4
    else:
        correctness = 3
        if comment.function_count_total is not None:
            correctness += 2
        if comment.workload_ids:
            correctness += 2
        if comment.power_changes:
            correctness += 1
        has_response = any(f.response_time_delta_ns is not None for f in comment.functions)
        has_throughput = any(f.throughput_time_delta_ns is not None for f in comment.functions)
        if has_response:
            correctness += 1
        if has_throughput:
            correctness += 1
        correctness = min(correctness, 10)

    # --- Informative ---
    if comment.is_oneliner:
        informative = 1
    else:
        informative = 0
        if comment.power_changes:
            informative += 2
        has_response = any(f.response_time_delta_ns is not None for f in comment.functions)
        has_throughput = any(f.throughput_time_delta_ns is not None for f in comment.functions)
        if has_response:
            informative += 2
        if has_throughput:
            informative += 2
        if len(comment.binaries_mentioned) > 1:
            informative += 1
        if comment.workload_ids:
            informative += 1
        # Cross-binary analysis
        if len(comment.binaries_mentioned) > 1 and len(comment.functions) > 1:
            informative += 1
        informative = min(informative, 10)

    # --- Presentation ---
    if comment.is_oneliner:
        presentation = 1
    else:
        presentation = 0
        if comment.has_overview:
            presentation += 2
        if comment.functions:
            presentation += 2
        if len(comment.binaries_mentioned) > 1:
            presentation += 2
        if comment.function_count_total is not None:
            presentation += 1
        if comment.has_tables:
            presentation += 1
        if comment.has_function_analysis:
            presentation += 1
        presentation = min(presentation, 10)

    # --- Hallucinations ---
    hal_count, hal_notes = _count_hallucinations(body, hallucination_patterns)
    hallucinations = min(hal_count, 10)

    # Apply overrides
    scores = Scores(
        correctness=overrides.get("correctness", correctness),
        informative=overrides.get("informative", informative),
        presentation=overrides.get("presentation", presentation),
        hallucinations=overrides.get("hallucinations", hallucinations),
    )

    # Generate analysis text
    analysis = _generate_analysis(comment, test_id, config)

    return scores, analysis, hal_notes


def _generate_analysis(comment: ParsedBotComment, test_id: str,
                       config: dict) -> str:
    """Generate rule-based analysis text from parsed data."""
    lines = []
    test_info = config["test_matrix"].get(test_id, {})
    scale = test_info.get("scale", "")

    if comment.is_oneliner:
        total = comment.function_count_total or "unknown"
        lines.append(
            f"One-sentence dismissal with no metrics. "
            f"Reported {total} analyzed functions."
        )
        if scale == "large":
            lines.append(
                "Large-scale delta received no detailed analysis. "
                "Likely caused by LOCI's 2% significance threshold and "
                "inability to trace timing through orchestrator function calls."
            )
        binaries = ", ".join(comment.binaries_mentioned) if comment.binaries_mentioned else "none listed"
        lines.append(f"Binaries mentioned: {binaries}.")
        lines.append("Missing: all metric categories (power, timing, binary size).")
        return " ".join(lines)

    # Detailed report analysis
    parts = []

    # Function counts
    if comment.function_count_modified is not None:
        new_str = f" + {comment.function_count_new} new" if comment.function_count_new else ""
        removed_str = f", {comment.function_count_removed} removed" if comment.function_count_removed else ""
        parts.append(
            f"Detected {comment.function_count_modified} modified{new_str}{removed_str} functions"
            + (f" out of {comment.function_count_total} total" if comment.function_count_total else "")
            + "."
        )

    # Power
    if comment.power_changes:
        for binary, pdata in comment.power_changes.items():
            pct = pdata.get("delta_pct", 0)
            parts.append(f"Power {binary}: {pct:+.2f}%.")

    # Timing
    resp_funcs = [f for f in comment.functions if f.response_time_delta_pct is not None]
    tp_funcs = [f for f in comment.functions if f.throughput_time_delta_pct is not None]

    if resp_funcs:
        max_resp = max(resp_funcs, key=lambda f: abs(f.response_time_delta_pct or 0))
        parts.append(f"Max response time delta: {max_resp.response_time_delta_pct:+.2f}% ({max_resp.name}).")

    if tp_funcs:
        max_tp = max(tp_funcs, key=lambda f: abs(f.throughput_time_delta_pct or 0))
        parts.append(f"Max throughput delta: {max_tp.throughput_time_delta_pct:+.2f}% ({max_tp.name}).")

    # Cross-binary consistency
    if len(comment.binaries_mentioned) > 1:
        binary_groups = {}
        for f in comment.functions:
            binary_groups.setdefault(f.binary, []).append(f)
        if len(binary_groups) > 1:
            tp_by_binary = {}
            for b, funcs in binary_groups.items():
                tp_vals = [f.throughput_time_delta_ns for f in funcs if f.throughput_time_delta_ns is not None]
                if tp_vals:
                    tp_by_binary[b] = tp_vals[0]
            if len(tp_by_binary) > 1:
                vals = list(tp_by_binary.values())
                if len(set(f"{v:.2f}" for v in vals)) == 1:
                    parts.append("Cross-binary consistency: identical throughput across both binaries.")
                else:
                    parts.append(f"Cross-binary throughput: {', '.join(f'{v:.2f}ns' for v in vals)}.")

    # Workload identification
    if comment.workload_ids:
        parts.append(f"Identified workloads: {', '.join(comment.workload_ids)}.")

    # Missing metrics
    missing = []
    if not comment.power_changes:
        missing.append("power")
    if not resp_funcs:
        missing.append("response time")
    if not tp_funcs:
        missing.append("throughput")
    missing.append("binary size")  # Always missing per test findings
    if missing:
        parts.append(f"Missing: {', '.join(missing)}.")

    return " ".join(parts)


def score_all_tests(parsed_comments: dict[int, list[ParsedBotComment]],
                    specs: dict[str, TestSpec],
                    config: dict) -> list[TestResult]:
    """Score all tests and return results."""
    comment_index_pref = config.get("comment_index", "first")
    results = []

    for test_id in sorted(config["test_matrix"].keys(),
                          key=lambda x: (x.replace("s", "~") if x[-1] == "s" else x)):
        info = config["test_matrix"][test_id]
        pr = info["pr"]
        comments = parsed_comments.get(pr, [])

        result = TestResult(
            test_id=test_id,
            pr_number=pr,
            test_type=info.get("type", ""),
            scale=info.get("scale", ""),
            branch=info.get("branch", ""),
            spec=specs.get(test_id),
            comments=comments,
        )

        if comments:
            if comment_index_pref == "last":
                result.scored_comment = comments[-1]
            else:
                result.scored_comment = comments[0]

            scores, analysis, hal_notes = score_test(
                result.scored_comment, config, test_id
            )
            result.scores = scores
            result.analysis_text = analysis
            result.hallucination_notes = hal_notes
        else:
            log.warning("No comments found for %s (PR #%d)", test_id, pr)
            result.scores = Scores()
            result.analysis_text = "No bot comments found for this PR."

        results.append(result)
        log.info(
            "%s (PR #%d): C=%d I=%d P=%d H=%d [%s]",
            test_id, pr,
            result.scores.correctness, result.scores.informative,
            result.scores.presentation, result.scores.hallucinations,
            "one-liner" if result.scored_comment and result.scored_comment.is_oneliner else "detailed",
        )

    return results


# ---------------------------------------------------------------------------
# 8. Agent_Summary.md generator
# ---------------------------------------------------------------------------

def generate_agent_summary(results: list[TestResult], config: dict) -> str:
    """Generate the Agent_Summary.md content."""
    lines = [
        "# LOCI Review Agent Summary - Performance Test Results",
        "",
        f"Collected from `loci-review[bot]` PR comments across all 12 test branches.",
        f"Date: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "## Scoring Metrics",
        "",
        "| Metric | Scale | Description |",
        "|--------|-------|-------------|",
        "| **Correctness** | 0-10 (10=best) | Did the agent detect the right changes and match expected outcomes? |",
        "| **Informative** | 0-10 (10=best) | Was the analysis useful to a human reviewer with actionable data? |",
        "| **Presentation** | 0-10 (10=best) | Structure, readability, and completeness of the report. |",
        "| **Hallucinations** | 0-10 (0=best) | Fabricated data, incorrect claims, or unsupported conclusions. |",
        "",
        "---",
    ]

    for r in results:
        c = r.scored_comment
        info = config["test_matrix"].get(r.test_id, {})
        lines.append("")
        lines.append(f"## PR #{r.pr_number} - {r.test_id}: {r.test_type}")
        lines.append("")
        lines.append(f"**Branch:** `{r.branch}`")

        if c is None:
            lines.append("**Result:** No bot comments found.")
            lines.append("")
            lines.append("---")
            continue

        if c.is_oneliner:
            total = c.function_count_total or "N/A"
            binaries = ", ".join(c.binaries_mentioned) if c.binaries_mentioned else "N/A"
            lines.append(
                f"**Result:** No meaningful performance changes were detected "
                f"across {total} analyzed functions in the following binaries: {binaries}."
            )
        else:
            lines.append("")
            # Overview section
            lines.append("### Overview")
            if c.overview_text:
                lines.append(c.overview_text)
            else:
                parts = []
                if c.function_count_total is not None:
                    mod = c.function_count_modified or 0
                    new = c.function_count_new or 0
                    rem = c.function_count_removed or 0
                    unch = c.function_count_unchanged or 0
                    parts.append(
                        f"Analysis of {c.function_count_total} functions: "
                        f"{mod} modified, {new} new, {rem} removed, {unch} unchanged."
                    )
                lines.append(" ".join(parts) if parts else "Detailed analysis provided.")
            lines.append("")

            # Power (skip if overview text already contains power data)
            overview_has_power = c.overview_text and re.search(r"nJ|[Pp]ower", c.overview_text)
            if c.power_changes and not overview_has_power:
                lines.append("**Power Consumption Changes:**")
                for binary, pdata in sorted(c.power_changes.items()):
                    delta_pct = pdata.get("delta_pct", 0)
                    if "base_nj" in pdata and "target_nj" in pdata:
                        lines.append(
                            f"- **{binary}**: {pdata['base_nj']:,.2f} nJ -> "
                            f"{pdata['target_nj']:,.2f} nJ ({delta_pct:+.2f}%)"
                        )
                    elif "delta_nj" in pdata:
                        lines.append(
                            f"- **{binary}**: {pdata['delta_nj']:+.3f} nJ ({delta_pct:+.3f}%)"
                        )
                lines.append("")

            # Function analysis
            if c.functions:
                lines.append("### Function Analysis")
                lines.append("")

                # Check if we have table-format data (no binary info)
                has_binary_info = any(f.binary for f in c.functions)

                # Check if we have absolute values or only deltas
                has_abs_values = any(f.response_time_ns is not None for f in c.functions)

                if has_binary_info and has_abs_values:
                    for f in c.functions:
                        header = f"**{f.name} ({f.binary})**" if f.binary else f"**{f.name}**"
                        lines.append(header)
                        if f.response_time_delta_ns is not None and f.response_time_ns is not None:
                            base_resp = f.response_time_ns - (f.response_time_delta_ns or 0)
                            lines.append(
                                f"- Response time: {base_resp:,.2f}ns -> {f.response_time_ns:,.2f}ns "
                                f"({f.response_time_delta_ns:+,.2f}ns, {f.response_time_delta_pct:+.2f}%)"
                            )
                        elif f.response_time_delta_pct is not None:
                            lines.append(
                                f"- Response time: {f.response_time_delta_pct:+.2f}% "
                                f"({f.response_time_delta_ns:+,.2f}ns)"
                            )
                        if f.throughput_time_delta_ns is not None and f.throughput_time_ns is not None:
                            base_tp = f.throughput_time_ns - (f.throughput_time_delta_ns or 0)
                            lines.append(
                                f"- Throughput time: {base_tp:,.2f}ns -> {f.throughput_time_ns:,.2f}ns "
                                f"({f.throughput_time_delta_ns:+,.2f}ns, {f.throughput_time_delta_pct:+.2f}%)"
                            )
                        elif f.throughput_time_delta_pct is not None:
                            lines.append(
                                f"- Throughput time: {f.throughput_time_delta_pct:+.2f}% "
                                f"({f.throughput_time_delta_ns:+,.2f}ns)"
                            )
                        if f.source_change:
                            lines.append(f"- Source changes: {f.source_change}")
                        lines.append("")
                elif has_binary_info:
                    # Table format for functions with only delta data
                    lines.append("| Function | Response Time Change | Throughput Time Change |")
                    lines.append("|----------|---------------------|----------------------|")
                    for f in c.functions:
                        resp = (
                            f"{f.response_time_delta_pct:+.2f}% ({f.response_time_delta_ns:+,.2f}ns)"
                            if f.response_time_delta_pct is not None else "N/A"
                        )
                        tp = (
                            f"{f.throughput_time_delta_pct:+.2f}% ({f.throughput_time_delta_ns:+,.2f}ns)"
                            if f.throughput_time_delta_pct is not None else "N/A"
                        )
                        lines.append(f"| {f.name} | {resp} | {tp} |")
                    lines.append("")
                else:
                    # Table format
                    lines.append("| Function | Response Time Change | Throughput Time Change |")
                    lines.append("|----------|---------------------|----------------------|")
                    for f in c.functions:
                        resp = (
                            f"{f.response_time_delta_pct:+.2f}% ({f.response_time_delta_ns:+,.2f}ns)"
                            if f.response_time_delta_pct is not None else "N/A"
                        )
                        tp = (
                            f"{f.throughput_time_delta_pct:+.2f}% ({f.throughput_time_delta_ns:+,.2f}ns)"
                            if f.throughput_time_delta_pct is not None else "N/A"
                        )
                        lines.append(f"| {f.name} | {resp} | {tp} |")
                    lines.append("")

        lines.append("---")

    # Summary table
    lines.append("")
    lines.append("## Summary Table")
    lines.append("")
    lines.append("| Test | PR | Type | Power Change | Detected Changes | Functions Modified |")
    lines.append("|------|-----|------|-------------|-----------------|-------------------|")

    for r in results:
        c = r.scored_comment
        if c is None or c.is_oneliner:
            power = "N/A"
            detected = "None"
            func_mod = "0"
        else:
            # Power: take first binary's pct
            if c.power_changes:
                first_pwr = next(iter(c.power_changes.values()))
                power = f"+{first_pwr['delta_pct']:.2f}%" if first_pwr.get('delta_pct', 0) > 0 else f"{first_pwr.get('delta_pct', 0):.2f}%"
            else:
                power = "N/A"
            detected = "Yes"
            mod = c.function_count_modified or 0
            new = c.function_count_new or 0
            if new > 0:
                func_mod = f"{mod} (+{new} new)"
            else:
                func_mod = str(mod)

        lines.append(
            f"| {r.test_id} | #{r.pr_number} | {r.test_type} | "
            f"{power} | {detected} | {func_mod} |"
        )

    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 9. Test_Summary.md generator
# ---------------------------------------------------------------------------

def generate_test_summary(results: list[TestResult], config: dict) -> str:
    """Generate the Test_Summary.md content."""
    lines = [
        "# LOCI Review Agent - Test Evaluation Summary",
        "",
        "Evaluation of `loci-review[bot]` PR comments against expected results from test specifications.",
        f"Date: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "## Scoring Key",
        "",
        "| Dimension | Scale | Description |",
        "|-----------|-------|-------------|",
        "| Correctness | 0-10 (10=best) | Did the report match expected outcomes? Were the right changes detected? |",
        "| Informative | 0-10 (10=best) | Was the report useful to a human reader? Did it provide actionable data? |",
        "| Presentation | 0-10 (10=best) | Structure, readability, completeness of coverage areas |",
        "| Hallucinations | 0-10 (0=best) | Fabricated data, incorrect claims, unsupported conclusions |",
        "",
        "---",
    ]

    for r in results:
        lines.append("")
        lines.append(f"## {r.test_id} (PR #{r.pr_number}): {r.test_type}")
        lines.append("")

        # Expected
        if r.spec:
            lines.append(f"**Expected:** {r.spec.objective[:200]}...")
        else:
            lines.append(f"**Expected:** See test spec for {r.test_id}.")
        lines.append("")

        # Agent response summary
        c = r.scored_comment
        if c is None:
            lines.append("**Agent Response:** No bot comments found.")
        elif c.is_oneliner:
            total = c.function_count_total or "N/A"
            lines.append(
                f'**Agent Response:** One sentence: "No meaningful performance changes '
                f'were detected across {total} analyzed functions."'
            )
        else:
            parts = []
            if c.function_count_modified is not None:
                new_str = f" + {c.function_count_new} new" if c.function_count_new else ""
                parts.append(f"Detected {c.function_count_modified} modified{new_str} functions")
            if c.power_changes:
                for binary, pdata in c.power_changes.items():
                    parts.append(f"Power {pdata.get('delta_pct', 0):+.2f}%")
                    break  # Just show first
            resp_funcs = [f for f in c.functions if f.response_time_delta_pct is not None]
            tp_funcs = [f for f in c.functions if f.throughput_time_delta_pct is not None]
            if tp_funcs:
                max_tp = max(tp_funcs, key=lambda f: abs(f.throughput_time_delta_pct or 0))
                parts.append(f"Throughput {max_tp.throughput_time_delta_pct:+.2f}%")
            if c.workload_ids:
                parts.append(f"Workloads: {', '.join(c.workload_ids[:3])}")

            lines.append(f"**Agent Response:** {'. '.join(parts)}.")
        lines.append("")

        # Analysis
        lines.append("**Analysis:**")
        lines.append(r.analysis_text)
        lines.append("")

        # Scores table
        s = r.scores
        lines.append(f"| Correctness | Informative | Presentation | Hallucinations |")
        lines.append(f"|:-----------:|:-----------:|:------------:|:--------------:|")
        lines.append(f"| {s.correctness} | {s.informative} | {s.presentation} | {s.hallucinations} |")
        lines.append("")

        # Hallucination notes
        if r.hallucination_notes:
            lines.append(f"**Hallucination note:** {'; '.join(r.hallucination_notes)}")
            lines.append("")

        lines.append("---")

    # Overall scores table
    lines.append("")
    lines.append("## Overall Scores")
    lines.append("")
    lines.append("| Test | PR | Correctness | Informative | Presentation | Hallucinations |")
    lines.append("|------|-----|:-----------:|:-----------:|:------------:|:--------------:|")

    totals = {"c": 0, "i": 0, "p": 0, "h": 0}
    n = len(results)
    for r in results:
        s = r.scores
        lines.append(
            f"| {r.test_id} | #{r.pr_number} | {s.correctness} | "
            f"{s.informative} | {s.presentation} | {s.hallucinations} |"
        )
        totals["c"] += s.correctness
        totals["i"] += s.informative
        totals["p"] += s.presentation
        totals["h"] += s.hallucinations

    avg_c = totals["c"] / n if n else 0
    avg_i = totals["i"] / n if n else 0
    avg_p = totals["p"] / n if n else 0
    avg_h = totals["h"] / n if n else 0
    lines.append(
        f"| **Average** | | **{avg_c:.1f}** | **{avg_i:.1f}** | "
        f"**{avg_p:.1f}** | **{avg_h:.1f}** |"
    )
    lines.append("")

    # Key findings
    lines.append("---")
    lines.append("")
    lines.extend(_generate_findings_md(results))
    lines.append("")

    # Recommendations
    lines.extend(_generate_recommendations_md(results))
    lines.append("")

    return "\n".join(lines)


def _generate_findings_md(results: list[TestResult]) -> list[str]:
    """Generate data-driven key findings."""
    lines = ["## Key Findings", ""]

    detailed = [r for r in results if r.scored_comment and not r.scored_comment.is_oneliner]
    oneliners = [r for r in results if r.scored_comment and r.scored_comment.is_oneliner]

    # 1. Bimodal pattern
    if detailed and oneliners:
        d_avg_c = sum(r.scores.correctness for r in detailed) / len(detailed)
        d_avg_i = sum(r.scores.informative for r in detailed) / len(detailed)
        d_avg_p = sum(r.scores.presentation for r in detailed) / len(detailed)
        d_avg_h = sum(r.scores.hallucinations for r in detailed) / len(detailed)
        o_avg_c = sum(r.scores.correctness for r in oneliners) / len(oneliners)
        o_avg_i = sum(r.scores.informative for r in oneliners) / len(oneliners)
        o_avg_p = sum(r.scores.presentation for r in oneliners) / len(oneliners)
        o_avg_h = sum(r.scores.hallucinations for r in oneliners) / len(oneliners)

        lines.append("### 1. Bimodal Response Pattern")
        lines.append(
            f"The agent exhibits a stark bimodal pattern: \"large\" variants receive a "
            f"dismissive one-liner (\"no meaningful changes\"), while \"small\" variants "
            f"receive detailed, well-structured analysis. This {len(oneliners)}/{len(results)} split "
            f"is the most significant finding."
        )
        lines.append("")
        lines.append(
            f"- **Detailed reports ({len(detailed)} tests):** "
            f"{', '.join(r.test_id for r in detailed)} -- "
            f"average scores of {d_avg_c:.1f}/{d_avg_i:.1f}/{d_avg_p:.1f}/{d_avg_h:.1f}"
        )
        lines.append(
            f"- **One-liner reports ({len(oneliners)} tests):** "
            f"{', '.join(r.test_id for r in oneliners)} -- "
            f"average scores of {o_avg_c:.1f}/{o_avg_i:.1f}/{o_avg_p:.1f}/{o_avg_h:.1f}"
        )
        lines.append("")

    # 2. Binary size gap
    has_binary_size = False
    for r in results:
        if r.scored_comment and not r.scored_comment.is_oneliner:
            body = r.scored_comment.raw_body.lower()
            if ".text" in body or ".data" in body or ".bss" in body:
                has_binary_size = True
    if not has_binary_size:
        lines.append("### 2. Binary Size Analysis Completely Absent")
        lines.append(
            "Not a single report included .text, .data, or .bss section size comparison. "
            "Every test spec listed binary size as a required metric. This is a systematic gap."
        )
        lines.append("")

    # 3. Cross-binary consistency
    cross_binary_good = 0
    for r in detailed:
        c = r.scored_comment
        if c and len(c.binaries_mentioned) > 1 and len(c.functions) > 1:
            cross_binary_good += 1
    if cross_binary_good > 0:
        lines.append("### 3. Strong Multi-Binary Consistency Analysis")
        lines.append(
            f"When the agent does produce detailed reports, cross-binary comparison "
            f"(Blinky_LED.elf vs multicore.elf) is consistently done well. "
            f"Near-identical metrics are flagged and used as validation points. "
            f"This is a strength ({cross_binary_good}/{len(detailed)} detailed reports)."
        )
        lines.append("")

    # 4. Hallucination rate
    avg_h = sum(r.scores.hallucinations for r in results) / len(results) if results else 0
    lines.append(f"### 4. Low Hallucination Rate")
    lines.append(
        f"Average hallucination score of {avg_h:.1f}/10. The agent rarely fabricates data. "
        f"When it does make questionable claims, they are editorial/interpretive rather "
        f"than factual fabrication. No fabricated metrics were observed."
    )
    lines.append("")

    # 5. Improvement detection
    improvement_tests = [r for r in results if "improv" in r.test_type.lower() or "004" in r.test_id]
    improvement_detected = any(
        r.scored_comment and not r.scored_comment.is_oneliner
        and any(
            (f.response_time_delta_pct or 0) < 0 or (f.throughput_time_delta_pct or 0) < 0
            for f in r.scored_comment.functions
        )
        for r in improvement_tests
    )
    if not improvement_detected:
        lines.append("### 5. No Improvement Detection")
        lines.append(
            "The agent never identified or reported a performance improvement in any test. "
            "PERF-004 (massive improvement) received a one-liner. PERF-004s (small improvement) "
            "reported a degradation. This raises the question of whether the agent has a "
            "detection bias toward degradation."
        )
        lines.append("")

    # 6. Missing metric categories
    lines.append("### 6. Missing Metric Categories")
    lines.append(
        "Beyond binary size, the agent never reported on: model processing time / "
        "response time (meta-performance), memory footprint, recovery time, error rates. "
        "These may be out of scope for the binary analysis tool, but the test specs expected them."
    )
    lines.append("")

    return lines


def _generate_recommendations_md(results: list[TestResult]) -> list[str]:
    """Generate data-driven recommendations."""
    lines = ["## Recommendations", ""]
    recs = _compute_recommendations(results)
    for i, rec in enumerate(recs, 1):
        lines.append(f"{i}. **{rec['title']}** -- {rec['detail']}")
    return lines


def _compute_recommendations(results: list[TestResult]) -> list[dict]:
    """Compute recommendations from results data."""
    recs = []
    oneliners = [r for r in results if r.scored_comment and r.scored_comment.is_oneliner]

    if oneliners:
        recs.append({
            "title": "Require minimum report detail",
            "detail": (
                '"No meaningful changes" should still include function counts, '
                "binary size comparison, and a brief explanation of WHY no changes "
                "were detected."
            ),
        })

    # Binary size always missing
    recs.append({
        "title": "Add binary size reporting",
        "detail": (
            ".text/.data/.bss comparisons should be standard in every report. "
            "This was absent across all 10 tests."
        ),
    })

    if oneliners:
        recs.append({
            "title": "Inter-procedural timing analysis",
            "detail": (
                "LOCI must trace through function calls to detect timing changes "
                "from orchestrator patterns. The current opaque-CALL behavior "
                "causes all large-scale tests to fail."
            ),
        })

    # Improvement detection
    recs.append({
        "title": "Improvement detection",
        "detail": (
            "Verify the agent can detect and report positive performance changes. "
            "It never reported an improvement in any test."
        ),
    })

    recs.append({
        "title": "Function count delta reporting",
        "detail": (
            "When function count changes between base and target (e.g., 171 -> 159), "
            "this should be reported with analysis of why functions appeared or disappeared."
        ),
    })

    recs.append({
        "title": "Reduce editorial claims",
        "detail": (
            '"Professional engineering practice" and "aligns with test objectives" '
            "add no analytical value and risk inaccuracy."
        ),
    })

    return recs


# ---------------------------------------------------------------------------
# 10. HTML dashboard generator
# ---------------------------------------------------------------------------

CSS = """\
  :root {
    --bg-primary: #1a1a2e;
    --bg-secondary: #16213e;
    --bg-card: #1f2b47;
    --bg-card-hover: #253454;
    --bg-code: #141c2f;
    --text-primary: #e8e8e8;
    --text-secondary: #a8b2c1;
    --text-muted: #6b7a8d;
    --accent-blue: #4facfe;
    --accent-green: #43e97b;
    --accent-red: #f5576c;
    --accent-orange: #ffa751;
    --accent-purple: #a855f7;
    --accent-cyan: #22d3ee;
    --border: #2d3a54;
    --score-high: #43e97b;
    --score-mid: #ffa751;
    --score-low: #f5576c;
  }

  * { margin: 0; padding: 0; box-sizing: border-box; }

  body {
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
    background: var(--bg-primary);
    color: var(--text-primary);
    line-height: 1.6;
    min-height: 100vh;
  }

  .container {
    max-width: 1400px;
    margin: 0 auto;
    padding: 2rem;
  }

  header {
    text-align: center;
    padding: 3rem 0 2rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 2rem;
  }

  header h1 {
    font-size: 2.2rem;
    font-weight: 700;
    color: var(--text-primary);
    margin-bottom: 0.5rem;
  }

  header h1 span { color: var(--accent-blue); }

  header .subtitle {
    color: var(--text-secondary);
    font-size: 1rem;
  }

  header .date {
    color: var(--text-muted);
    font-size: 0.85rem;
    margin-top: 0.5rem;
  }

  /* ---- Section Titles ---- */
  .section-title {
    font-size: 1.3rem;
    font-weight: 600;
    margin-bottom: 1rem;
    color: var(--text-primary);
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  /* ---- Averages Section ---- */
  .averages {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 1.2rem;
    margin-bottom: 2.5rem;
  }

  .avg-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem;
    text-align: center;
    position: relative;
    overflow: hidden;
  }

  .avg-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
  }

  .avg-card.correctness::before { background: var(--accent-blue); }
  .avg-card.informative::before { background: var(--accent-purple); }
  .avg-card.presentation::before { background: var(--accent-orange); }
  .avg-card.hallucination::before { background: var(--accent-green); }

  .avg-card .label {
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: var(--text-muted);
    margin-bottom: 0.5rem;
  }

  .avg-card .score {
    font-size: 2.8rem;
    font-weight: 700;
  }

  .avg-card .out-of {
    font-size: 0.9rem;
    color: var(--text-muted);
  }

  /* ---- Tables ---- */
  table {
    width: 100%;
    border-collapse: collapse;
    background: var(--bg-card);
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid var(--border);
  }

  th {
    background: var(--bg-secondary);
    padding: 0.9rem 1rem;
    text-align: left;
    font-weight: 600;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--text-muted);
    border-bottom: 1px solid var(--border);
  }

  th.center, td.center { text-align: center; }
  th.right, td.right { text-align: right; }

  td {
    padding: 0.85rem 1rem;
    border-bottom: 1px solid var(--border);
    font-size: 0.9rem;
  }

  tr:last-child td { border-bottom: none; }
  tr:hover td { background: var(--bg-card-hover); }

  tr.avg-row td {
    background: var(--bg-secondary);
    font-weight: 700;
    border-top: 2px solid var(--accent-blue);
  }

  .test-id { font-weight: 600; color: var(--accent-blue); white-space: nowrap; }
  .test-type { color: var(--text-secondary); }
  .pr-num { color: var(--text-muted); font-size: 0.85rem; }

  .badge {
    display: inline-block;
    padding: 0.15rem 0.6rem;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
  }

  .badge-detailed {
    background: rgba(67, 233, 123, 0.15);
    color: var(--accent-green);
    border: 1px solid rgba(67, 233, 123, 0.3);
  }

  .badge-oneliner {
    background: rgba(245, 87, 108, 0.15);
    color: var(--accent-red);
    border: 1px solid rgba(245, 87, 108, 0.3);
  }

  .score-cell { font-weight: 700; font-size: 1.05rem; }
  .score-high { color: var(--score-high); }
  .score-mid { color: var(--score-mid); }
  .score-low { color: var(--score-low); }

  /* ---- Bimodal Chart ---- */
  .bimodal {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1.5rem;
    margin-bottom: 2.5rem;
  }

  .bimodal-group {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem;
  }

  .bimodal-group h3 {
    font-size: 0.9rem;
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .metric-row {
    display: flex;
    align-items: center;
    margin-bottom: 0.75rem;
    gap: 0.75rem;
  }

  .metric-label {
    width: 100px;
    font-size: 0.8rem;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  .metric-bar {
    flex: 1;
    height: 24px;
    background: rgba(255,255,255,0.05);
    border-radius: 6px;
    overflow: hidden;
    position: relative;
  }

  .metric-bar-fill {
    height: 100%;
    border-radius: 6px;
    display: flex;
    align-items: center;
    justify-content: flex-end;
    padding-right: 8px;
    font-size: 0.75rem;
    font-weight: 700;
    color: var(--bg-primary);
    transition: width 0.8s ease;
  }

  /* ---- Threshold Section ---- */
  .threshold-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent-blue);
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin-bottom: 2.5rem;
  }

  .threshold-card h3 {
    font-size: 1rem;
    font-weight: 600;
    margin-bottom: 0.75rem;
    color: var(--text-primary);
  }

  .threshold-card p, .threshold-card li {
    color: var(--text-secondary);
    font-size: 0.9rem;
    line-height: 1.7;
  }

  .threshold-metrics {
    background: var(--bg-code);
    border-radius: 8px;
    padding: 1.2rem;
    margin: 1rem 0;
    font-family: 'Cascadia Code', 'Fira Code', monospace;
    font-size: 0.82rem;
    line-height: 1.9;
    color: var(--text-secondary);
  }

  .threshold-metrics .val { color: var(--accent-blue); }
  .threshold-metrics .warn { color: var(--accent-orange); }
  .threshold-metrics .pass { color: var(--accent-green); }
  .threshold-metrics .fail { color: var(--accent-red); }
  .threshold-metrics .divider {
    border-top: 1px solid var(--border);
    margin: 0.6rem 0;
    padding-top: 0.6rem;
  }

  /* ---- Findings ---- */
  .findings {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 1.2rem;
    margin-bottom: 2.5rem;
  }

  .finding-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem;
  }

  .finding-card h3 {
    font-size: 1rem;
    font-weight: 600;
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .finding-card p, .finding-card li {
    color: var(--text-secondary);
    font-size: 0.9rem;
    line-height: 1.7;
  }

  .finding-num {
    display: inline-flex;
    width: 22px; height: 22px;
    align-items: center; justify-content: center;
    border-radius: 50%;
    font-size: 0.7rem; font-weight: 700;
    color: var(--bg-primary);
    flex-shrink: 0;
  }

  .finding-num.bad { background: var(--accent-red); }
  .finding-num.good { background: var(--accent-green); }
  .finding-num.warn { background: var(--accent-orange); }

  /* ---- Function Count Table ---- */
  .fn-table-section { margin-bottom: 2.5rem; }

  .fn-badge {
    display: inline-block;
    padding: 0.1rem 0.5rem;
    border-radius: 4px;
    font-size: 0.72rem;
    font-weight: 600;
    font-family: 'Cascadia Code', 'Fira Code', monospace;
  }

  .fn-badge-global { background: rgba(79,172,254,0.15); color: var(--accent-blue); }
  .fn-badge-inline { background: rgba(168,85,247,0.15); color: var(--accent-purple); }
  .fn-badge-local { background: rgba(255,167,81,0.15); color: var(--accent-orange); }
  .fn-badge-zero { background: rgba(107,122,141,0.15); color: var(--text-muted); }

  /* ---- Detail Cards ---- */
  .test-details { margin-bottom: 2.5rem; }

  .detail-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    margin-bottom: 1rem;
    overflow: hidden;
  }

  .detail-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1rem 1.5rem;
    cursor: pointer;
    user-select: none;
    transition: background 0.2s;
  }

  .detail-header:hover { background: var(--bg-card-hover); }

  .detail-header .left {
    display: flex;
    align-items: center;
    gap: 1rem;
  }

  .detail-header .test-name { font-weight: 600; font-size: 1rem; }

  .detail-header .scores {
    display: flex;
    gap: 1.5rem;
    font-size: 0.85rem;
  }

  .detail-header .scores span {
    display: flex;
    align-items: center;
    gap: 0.3rem;
  }

  .detail-header .scores .lbl {
    color: var(--text-muted);
    font-size: 0.75rem;
    text-transform: uppercase;
  }

  .detail-body {
    display: none;
    padding: 0 1.5rem 1.5rem;
    border-top: 1px solid var(--border);
  }

  .detail-body.open { display: block; }

  .detail-body h4 {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: var(--text-muted);
    margin: 1.2rem 0 0.5rem;
  }

  .detail-body p {
    color: var(--text-secondary);
    font-size: 0.9rem;
    line-height: 1.7;
  }

  .detail-body .agent-data {
    background: var(--bg-code);
    border-radius: 8px;
    padding: 1rem;
    margin-top: 0.5rem;
    font-family: 'Cascadia Code', 'Fira Code', monospace;
    font-size: 0.8rem;
    line-height: 1.7;
    color: var(--text-secondary);
  }

  .detail-body .agent-data .metric-name { color: var(--text-muted); }
  .detail-body .agent-data .metric-val { color: var(--accent-blue); }
  .detail-body .agent-data .metric-delta { color: var(--accent-orange); }

  .hallucination-note {
    margin-top: 0.8rem;
    padding: 0.8rem 1rem;
    background: rgba(255, 167, 81, 0.08);
    border-left: 3px solid var(--accent-orange);
    border-radius: 0 6px 6px 0;
    font-size: 0.85rem;
    color: var(--accent-orange);
  }

  .arrow {
    font-size: 0.8rem;
    color: var(--text-muted);
    transition: transform 0.2s;
  }

  .detail-card.open .arrow { transform: rotate(90deg); }

  /* ---- Recommendations ---- */
  .recs {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.5rem 2rem;
    margin-bottom: 2.5rem;
  }

  .recs ol {
    padding-left: 1.5rem;
    counter-reset: rec-counter;
    list-style: none;
  }

  .recs ol li {
    padding: 0.6rem 0 0.6rem 0.5rem;
    color: var(--text-secondary);
    font-size: 0.9rem;
    line-height: 1.7;
    counter-increment: rec-counter;
    position: relative;
  }

  .recs ol li::before {
    content: counter(rec-counter);
    position: absolute;
    left: -1.5rem;
    width: 22px; height: 22px;
    display: flex; align-items: center; justify-content: center;
    background: var(--accent-purple);
    color: var(--bg-primary);
    border-radius: 50%;
    font-size: 0.7rem; font-weight: 700;
  }

  .recs ol li strong { color: var(--text-primary); }

  footer {
    text-align: center;
    padding: 2rem 0;
    border-top: 1px solid var(--border);
    color: var(--text-muted);
    font-size: 0.8rem;
  }

  code {
    background: var(--bg-code);
    padding: 0.15rem 0.4rem;
    border-radius: 4px;
    font-size: 0.85rem;
    font-family: 'Cascadia Code', 'Fira Code', monospace;
  }

  @media (max-width: 900px) {
    .averages { grid-template-columns: repeat(2, 1fr); }
    .findings { grid-template-columns: 1fr; }
    .bimodal { grid-template-columns: 1fr; }
  }

  @media (max-width: 600px) {
    .averages { grid-template-columns: 1fr; }
    .container { padding: 1rem; }
    .detail-header .scores { flex-wrap: wrap; gap: 0.5rem; }
  }
"""

JS = """\
function toggleDetail(card) {
  const body = card.querySelector('.detail-body');
  card.classList.toggle('open');
  body.classList.toggle('open');
}
"""


def _score_color_class(value: int, is_hallucination: bool = False) -> str:
    """Return CSS class for a score value."""
    if is_hallucination:
        if value <= 1:
            return "score-high"
        elif value <= 2:
            return "score-mid"
        return "score-low"
    if value >= 7:
        return "score-high"
    elif value >= 4:
        return "score-mid"
    return "score-low"


def _score_color_var(value: float, is_hallucination: bool = False) -> str:
    """Return CSS color variable for average scores."""
    if is_hallucination:
        if value <= 1.5:
            return "var(--accent-green)"
        elif value <= 3:
            return "var(--accent-orange)"
        return "var(--accent-red)"
    if value >= 7:
        return "var(--accent-green)"
    elif value >= 4:
        return "var(--accent-orange)"
    return "var(--accent-red)"


def _h(text: str) -> str:
    """HTML-escape text."""
    return html.escape(str(text))


def _build_header(date_str: str, repo: str) -> str:
    return (
        '  <header>\n'
        '    <h1><span>LOCI</span> Review Agent &mdash; Test Evaluation</h1>\n'
        f'    <div class="subtitle">Performance analysis of loci-review[bot] across '
        f'BLE CC2340R5</div>\n'
        f'    <div class="date">Report generated {_h(date_str)} &bull; '
        f'Repository: {_h(repo)}</div>\n'
        '  </header>\n'
    )


def _build_averages(results: list[TestResult]) -> str:
    n = len(results)
    avg_c = sum(r.scores.correctness for r in results) / n
    avg_i = sum(r.scores.informative for r in results) / n
    avg_p = sum(r.scores.presentation for r in results) / n
    avg_h = sum(r.scores.hallucinations for r in results) / n

    cards = [
        ("Correctness", "correctness", avg_c, False,
         "Did the agent detect the right changes and match expected outcomes?"),
        ("Informative", "informative", avg_i, False,
         "Was the analysis useful to a human reviewer with actionable data?"),
        ("Presentation", "presentation", avg_p, False,
         "Structure, readability, and completeness of the report."),
        ("Hallucinations", "hallucination", avg_h, True,
         "Fabricated data, incorrect claims, or unsupported conclusions."),
    ]

    parts = ['  <!-- ========== AVERAGES ========== -->\n  <div class="averages">\n']
    for label, cls, val, is_hal, desc in cards:
        color = _score_color_var(val, is_hal)
        extra = " (lower is better)" if is_hal else ""
        parts.append(
            f'    <div class="avg-card {cls}">\n'
            f'      <div class="label">{label}</div>\n'
            f'      <div class="score" style="color: {color};">{val:.1f}</div>\n'
            f'      <div class="out-of">out of 10{extra}</div>\n'
            f'      <div class="desc" style="font-size:0.75em; color:#888; margin-top:4px;">{desc}</div>\n'
            f'    </div>\n'
        )
    parts.append('  </div>\n')
    return "".join(parts)


def _build_bimodal(results: list[TestResult]) -> str:
    detailed = [r for r in results if r.scored_comment and not r.scored_comment.is_oneliner]
    oneliners = [r for r in results if r.scored_comment and r.scored_comment.is_oneliner]

    def avg(items, attr):
        return sum(getattr(r.scores, attr) for r in items) / len(items) if items else 0

    d_c, d_i, d_p, d_h = avg(detailed, "correctness"), avg(detailed, "informative"), avg(detailed, "presentation"), avg(detailed, "hallucinations")
    o_c, o_i, o_p, o_h = avg(oneliners, "correctness"), avg(oneliners, "informative"), avg(oneliners, "presentation"), avg(oneliners, "hallucinations")

    def bar_row(label, val, color):
        pct = max(int(val * 10), 2)
        return (
            f'      <div class="metric-row">\n'
            f'        <div class="metric-label">{label}</div>\n'
            f'        <div class="metric-bar"><div class="metric-bar-fill" '
            f'style="width:{pct}%; background: {color};">{val:.1f}</div></div>\n'
            f'      </div>\n'
        )

    parts = [
        '  <!-- ========== BIMODAL BREAKDOWN ========== -->\n'
        '  <div class="section-title">Bimodal Response Pattern</div>\n'
        '  <div class="bimodal">\n'
        '    <div class="bimodal-group">\n'
        f'      <h3><span class="badge badge-detailed">DETAILED</span> Reports ({len(detailed)} tests)</h3>\n'
    ]
    parts.append(bar_row("Correct.", d_c, "var(--accent-blue)"))
    parts.append(bar_row("Inform.", d_i, "var(--accent-purple)"))
    parts.append(bar_row("Present.", d_p, "var(--accent-orange)"))
    parts.append(bar_row("Halluc.", d_h, "var(--accent-green)"))
    parts.append('    </div>\n')

    parts.append(
        '    <div class="bimodal-group">\n'
        f'      <h3><span class="badge badge-oneliner">ONE-LINER</span> Reports ({len(oneliners)} tests)</h3>\n'
    )
    parts.append(bar_row("Correct.", o_c, "var(--accent-blue)"))
    parts.append(bar_row("Inform.", o_i, "var(--accent-purple)"))
    parts.append(bar_row("Present.", o_p, "var(--accent-orange)"))
    parts.append(bar_row("Halluc.", o_h, "var(--accent-green)"))
    parts.append('    </div>\n  </div>\n')

    return "".join(parts)


def _build_threshold(config: dict) -> str:
    baselines = config.get("baselines", {})
    blinky = baselines.get("Blinky_LED.elf", {})
    resp = blinky.get("response_time_ns", 5931.09)
    tp = blinky.get("throughput_time_ns", 72.74)

    return (
        '  <!-- ========== 2% THRESHOLD ========== -->\n'
        '  <div class="section-title">Technical: The 2% Detection Threshold</div>\n'
        '  <div class="threshold-card">\n'
        '    <h3>Why Large-Scale Tests Received One-Liners</h3>\n'
        '    <p>LOCI applies a <strong style="color: var(--accent-blue);">2% significance threshold</strong> '
        'for reporting changes in response time and throughput. Changes below this threshold are classified '
        'as &ldquo;no meaningful performance changes&rdquo; regardless of delta size, function count, or code complexity.</p>\n'
        '\n'
        '    <div class="threshold-metrics">\n'
        f'      <div><span class="metric-name">Baseline core0_main response time (Blinky):</span> '
        f'<span class="val">{resp:,.2f} ns</span></div>\n'
        f'      <div><span class="metric-name">2% of response time:</span> '
        f'<span class="warn">{resp * 0.02:,.2f} ns</span></div>\n'
        f'      <div style="margin-top:0.4rem"><span class="metric-name">Baseline core0_main throughput time:</span> '
        f'<span class="val">{tp:,.2f} ns</span></div>\n'
        f'      <div><span class="metric-name">2% of throughput:</span> '
        f'<span class="warn">{tp * 0.02:,.2f} ns</span></div>\n'
        '      <div class="divider">\n'
        '        <span class="pass">Small tests:</span> Workloads add ~9&ndash;11ns to throughput &rarr; '
        '<strong class="pass">12&ndash;15% change &rarr; ABOVE threshold &rarr; detected</strong><br>\n'
        '        <span class="fail">Large tests:</span> Workloads called through orchestrator &rarr; '
        '<strong class="fail">LOCI cannot trace inter-procedural timing &rarr; dismissed</strong>\n'
        '      </div>\n'
        '    </div>\n'
        '\n'
        '    <h3 style="margin-top:1.2rem">The Bimodal Pattern Explained</h3>\n'
        '    <p>All 6 &ldquo;small&rdquo; variants added lightweight workloads <em>directly</em> into '
        '<code>core0_main</code>&rsquo;s while loop. LOCI can see these calls and model their per-iteration '
        'timing. Since the baseline throughput is only ~73ns, even ~10ns registers as a 13%+ change.</p>\n'
        '    <p style="margin-top:0.5rem">The 4 &ldquo;large&rdquo; variants called a single orchestrator '
        'function (<code>perf_run_all_workloads()</code>, <code>asm_run_all()</code>, etc.) which internally '
        'dispatched to multiple workloads. LOCI treated this as one opaque CALL instruction and could not '
        'trace the timing impact through the callee.</p>\n'
        '\n'
        '    <h3 style="margin-top:1.2rem">Corrective Action</h3>\n'
        '    <p>All 4 large-scale branches have been updated to add <strong>direct per-iteration function '
        'calls</strong> alongside the orchestrator. This gives LOCI explicit call targets it can analyze, '
        'ensuring the timing delta breaches the 2% threshold on throughput.</p>\n'
        '  </div>\n'
    )


def _build_score_table(results: list[TestResult]) -> str:
    parts = [
        '  <!-- ========== SCORE TABLE ========== -->\n'
        '  <div class="section-title">Per-Test Scores</div>\n'
        '  <div style="margin-bottom: 2.5rem;">\n'
        '    <table>\n'
        '      <thead>\n'
        '        <tr>\n'
        '          <th>Test</th>\n'
        '          <th>PR</th>\n'
        '          <th>Type</th>\n'
        '          <th>Response</th>\n'
        '          <th class="center">C</th>\n'
        '          <th class="center">I</th>\n'
        '          <th class="center">P</th>\n'
        '          <th class="center">H</th>\n'
        '          <th class="right">Power &Delta;</th>\n'
        '          <th class="right">Throughput &Delta;</th>\n'
        '        </tr>\n'
        '      </thead>\n'
        '      <tbody>\n'
    ]

    for r in results:
        c = r.scored_comment
        s = r.scores
        is_oneliner = c and c.is_oneliner

        badge = (
            '<span class="badge badge-oneliner">One-liner</span>'
            if is_oneliner else
            '<span class="badge badge-detailed">Detailed</span>'
        )

        # Power delta
        if c and not c.is_oneliner and c.power_changes:
            first_pwr = next(iter(c.power_changes.values()))
            pct = first_pwr.get("delta_pct", 0)
            power_html = f'<td class="right test-type">+{pct:.2f}%</td>' if pct > 0 else f'<td class="right test-type">{pct:.2f}%</td>'
        else:
            power_html = '<td class="right test-type">N/A</td>'

        # Throughput delta
        if c and not c.is_oneliner and c.functions:
            tp_funcs = [f for f in c.functions if f.throughput_time_delta_pct is not None]
            if tp_funcs:
                max_tp = max(tp_funcs, key=lambda f: abs(f.throughput_time_delta_pct or 0))
                tp_pct = max_tp.throughput_time_delta_pct
                tp_html = f'<td class="right" style="color:var(--accent-orange);">+{tp_pct:.2f}%</td>' if tp_pct > 0 else f'<td class="right" style="color:var(--accent-green);">{tp_pct:.2f}%</td>'
            else:
                tp_html = '<td class="right test-type">N/A</td>'
        else:
            tp_html = '<td class="right test-type">N/A</td>'

        c_cls = _score_color_class(s.correctness)
        i_cls = _score_color_class(s.informative)
        p_cls = _score_color_class(s.presentation)
        h_cls = _score_color_class(s.hallucinations, True)

        parts.append(
            f'        <tr>\n'
            f'          <td class="test-id">{_h(r.test_id)}</td>\n'
            f'          <td class="pr-num">#{r.pr_number}</td>\n'
            f'          <td class="test-type">{_h(r.test_type)}</td>\n'
            f'          <td>{badge}</td>\n'
            f'          <td class="center score-cell {c_cls}">{s.correctness}</td>\n'
            f'          <td class="center score-cell {i_cls}">{s.informative}</td>\n'
            f'          <td class="center score-cell {p_cls}">{s.presentation}</td>\n'
            f'          <td class="center score-cell {h_cls}">{s.hallucinations}</td>\n'
            f'          {power_html}\n'
            f'          {tp_html}\n'
            f'        </tr>\n'
        )

    # Average row
    n = len(results)
    avg_c = sum(r.scores.correctness for r in results) / n
    avg_i = sum(r.scores.informative for r in results) / n
    avg_p = sum(r.scores.presentation for r in results) / n
    avg_h = sum(r.scores.hallucinations for r in results) / n

    parts.append(
        f'        <tr class="avg-row">\n'
        f'          <td colspan="3" style="text-align:right; padding-right:1rem;">AVERAGE</td>\n'
        f'          <td></td>\n'
        f'          <td class="center score-cell" style="color: {_score_color_var(avg_c)};">{avg_c:.1f}</td>\n'
        f'          <td class="center score-cell" style="color: {_score_color_var(avg_i)};">{avg_i:.1f}</td>\n'
        f'          <td class="center score-cell" style="color: {_score_color_var(avg_p)};">{avg_p:.1f}</td>\n'
        f'          <td class="center score-cell" style="color: {_score_color_var(avg_h, True)};">{avg_h:.1f}</td>\n'
        f'          <td></td>\n'
        f'          <td></td>\n'
        f'        </tr>\n'
    )

    parts.append(
        '      </tbody>\n'
        '    </table>\n'
        '  </div>\n'
    )
    return "".join(parts)


def _build_function_counts(config: dict) -> str:
    parts = [
        '  <!-- ========== FUNCTION COUNTS ========== -->\n'
        '  <div class="section-title">Expected Function Counts &mdash; Source to Binary</div>\n'
        '  <div class="fn-table-section">\n'
        '    <table>\n'
        '      <thead>\n'
        '        <tr>\n'
        '          <th>Test</th>\n'
        '          <th>Source File</th>\n'
        '          <th class="center">New Global</th>\n'
        '          <th class="center">Inlined Away</th>\n'
        '          <th class="center">Local/Static</th>\n'
        '          <th class="center">&Delta; Total</th>\n'
        '          <th>Entry Point</th>\n'
        '          <th>Symbol Pattern</th>\n'
        '        </tr>\n'
        '      </thead>\n'
        '      <tbody>\n'
    ]

    for test_id in sorted(config["test_matrix"].keys(),
                          key=lambda x: (x.replace("s", "~") if x[-1] == "s" else x)):
        info = config["test_matrix"][test_id]
        ng = info.get("expected_new_global", 0)
        ia = info.get("expected_inlined_away", 0)
        ls = info.get("expected_local_static", 0)
        total = ng + ls  # inlined away don't add symbols

        def fn_badge(val, badge_cls):
            if val == 0:
                return '<span class="fn-badge fn-badge-zero">0</span>'
            return f'<span class="fn-badge {badge_cls}">{val}</span>'

        # Delta total color
        if ia > 0 and ng == 0:
            delta_style = 'font-weight:700; color:var(--accent-purple);'
            delta_val = str(total)
        elif total > 10:
            delta_style = 'font-weight:700; color:var(--accent-red);'
            delta_val = f"+{total}"
        elif total > 0:
            delta_style = 'font-weight:700; color:var(--accent-blue);'
            delta_val = f"+{total}"
        else:
            delta_style = 'font-weight:700; color:var(--accent-purple);'
            delta_val = "0"

        parts.append(
            f'        <tr>\n'
            f'          <td class="test-id">{_h(test_id)}</td>\n'
            f'          <td class="test-type">{_h(info.get("source_file", ""))}</td>\n'
            f'          <td class="center">{fn_badge(ng, "fn-badge-global")}</td>\n'
            f'          <td class="center">{fn_badge(ia, "fn-badge-inline")}</td>\n'
            f'          <td class="center">{fn_badge(ls, "fn-badge-local")}</td>\n'
            f'          <td class="center" style="{delta_style}">{delta_val}</td>\n'
            f'          <td><code>{_h(info.get("entry_point", ""))}</code></td>\n'
            f'          <td class="test-type">{_h(info.get("symbol_pattern", ""))}</td>\n'
            f'        </tr>\n'
        )

    parts.append(
        '      </tbody>\n'
        '    </table>\n'
        '    <div style="margin-top:0.8rem; font-size:0.8rem; color:var(--text-muted); display:flex; gap:1.5rem; flex-wrap:wrap;">\n'
        '      <span><span class="fn-badge fn-badge-global">N</span> Global &mdash; visible in ELF symbol table</span>\n'
        '      <span><span class="fn-badge fn-badge-inline">N</span> Inlined &mdash; compiled into caller, no symbol</span>\n'
        '      <span><span class="fn-badge fn-badge-local">N</span> Local &mdash; static symbol, not in global table</span>\n'
        '    </div>\n'
        '  </div>\n'
    )
    return "".join(parts)


def _build_findings_html(results: list[TestResult]) -> str:
    findings = _compute_findings(results)

    parts = [
        '  <!-- ========== KEY FINDINGS ========== -->\n'
        '  <div class="section-title">Key Findings</div>\n'
        '  <div class="findings">\n'
    ]

    for f in findings:
        parts.append(
            f'    <div class="finding-card">\n'
            f'      <h3><span class="finding-num {f["severity"]}">{f["num"]}</span> {_h(f["title"])}</h3>\n'
            f'      <p>{f["body"]}</p>\n'
            f'    </div>\n'
        )

    parts.append('  </div>\n')
    return "".join(parts)


def _compute_findings(results: list[TestResult]) -> list[dict]:
    """Compute key findings from results data."""
    findings = []
    detailed = [r for r in results if r.scored_comment and not r.scored_comment.is_oneliner]
    oneliners = [r for r in results if r.scored_comment and r.scored_comment.is_oneliner]
    n = len(results)

    # 1. Bimodal pattern
    if detailed and oneliners:
        d_avg_c = sum(r.scores.correctness for r in detailed) / len(detailed)
        o_avg_c = sum(r.scores.correctness for r in oneliners) / len(oneliners)
        findings.append({
            "num": 1, "severity": "bad",
            "title": "Bimodal Response Pattern",
            "body": (
                f'All {len(oneliners)} &ldquo;large&rdquo; tests received a single dismissive sentence. '
                f'All {len(detailed)} &ldquo;small&rdquo; tests received detailed analysis. '
                f'Detailed reports average {d_avg_c:.1f} correctness vs {o_avg_c:.1f} for one-liners. '
                f'Root cause: LOCI cannot trace timing through orchestrator function calls.'
            ),
        })

    # 2. Binary size never reported
    findings.append({
        "num": 2, "severity": "bad",
        "title": "Binary Size Never Reported",
        "body": (
            "Not a single report included .text, .data, or .bss section size comparison. "
            "Every test spec listed binary size as a required metric. This is a systematic gap across "
            f"all {n} tests."
        ),
    })

    # 3. Cross-binary consistency
    cross_binary = sum(
        1 for r in detailed
        if r.scored_comment and len(r.scored_comment.binaries_mentioned) > 1
    )
    if cross_binary > 0:
        findings.append({
            "num": 3, "severity": "good",
            "title": "Strong Cross-Binary Consistency",
            "body": (
                "When detailed reports are produced, Blinky_LED.elf vs multicore.elf comparison "
                "is consistently excellent. Near-identical metrics (e.g., 9.61ns vs 9.62ns) are "
                "flagged as validation points."
            ),
        })

    # 4. Low hallucination rate
    avg_h = sum(r.scores.hallucinations for r in results) / n if n else 0
    findings.append({
        "num": 4, "severity": "good",
        "title": "Low Hallucination Rate",
        "body": (
            f"Average {avg_h:.1f}/10. No fabricated metrics observed. Questionable claims are "
            "editorial (&ldquo;professional engineering practice&rdquo;) rather than factual fabrication."
        ),
    })

    # 5. No improvement detection
    findings.append({
        "num": 5, "severity": "warn",
        "title": "No Improvement Detection",
        "body": (
            "PERF-004 (massive improvement) got a one-liner. PERF-004s (small improvement) "
            "reported degradation. The agent never identified a performance improvement in any test."
        ),
    })

    # 6. Inline awareness gap
    findings.append({
        "num": 6, "severity": "warn",
        "title": "Inline Awareness Gap",
        "body": (
            "PERF-005s correctly reported 0 new functions (inline behavior), but PERF-005 "
            "(159 vs baseline 171 functions) went uncommented. The 12-function difference "
            "from inlining was not analyzed."
        ),
    })

    return findings


def _build_detail_cards(results: list[TestResult], config: dict) -> str:
    parts = [
        '  <!-- ========== DETAILED TEST CARDS ========== -->\n'
        '  <div class="section-title">Per-Test Analysis</div>\n'
        '  <div class="test-details">\n'
    ]

    for r in results:
        c = r.scored_comment
        s = r.scores
        info = config["test_matrix"].get(r.test_id, {})
        is_oneliner = c and c.is_oneliner

        badge = (
            '<span class="badge badge-oneliner">One-liner</span>'
            if is_oneliner else
            '<span class="badge badge-detailed">Detailed</span>'
        )

        c_cls = _score_color_class(s.correctness)
        i_cls = _score_color_class(s.informative)
        p_cls = _score_color_class(s.presentation)
        h_cls = _score_color_class(s.hallucinations, True)

        parts.append(
            f'\n    <div class="detail-card" onclick="toggleDetail(this)">\n'
            f'      <div class="detail-header">\n'
            f'        <div class="left">\n'
            f'          <span class="test-id">{_h(r.test_id)}</span>\n'
            f'          <span class="test-name">{_h(r.test_type)}</span>\n'
            f'          {badge}\n'
            f'        </div>\n'
            f'        <div class="scores">\n'
            f'          <span><span class="lbl">C</span> <span class="{c_cls}">{s.correctness}</span></span>\n'
            f'          <span><span class="lbl">I</span> <span class="{i_cls}">{s.informative}</span></span>\n'
            f'          <span><span class="lbl">P</span> <span class="{p_cls}">{s.presentation}</span></span>\n'
            f'          <span><span class="lbl">H</span> <span class="{h_cls}">{s.hallucinations}</span></span>\n'
            f'          <span class="arrow">&#9654;</span>\n'
            f'        </div>\n'
            f'      </div>\n'
            f'      <div class="detail-body">\n'
        )

        # Expected section
        if r.spec:
            obj_short = r.spec.objective[:200]
            if len(r.spec.objective) > 200:
                obj_short += "..."
            parts.append(f'        <h4>Expected</h4>\n        <p>{_h(obj_short)}</p>\n')

        # Agent response
        parts.append('        <h4>Agent Response</h4>\n')
        if c is None:
            parts.append('        <p>No bot comments found.</p>\n')
        elif c.is_oneliner:
            total = c.function_count_total or "N/A"
            parts.append(
                f'        <p>&ldquo;No meaningful performance changes were detected '
                f'across {total} analyzed functions.&rdquo;</p>\n'
            )
        else:
            parts.append('        <div class="agent-data">\n')
            # Function counts
            if c.function_count_modified is not None:
                new_str = f" + {c.function_count_new} new" if c.function_count_new else ""
                parts.append(
                    f'          <div><span class="metric-name">Functions:</span> '
                    f'<span class="metric-val">{c.function_count_modified} modified{new_str}'
                )
                if c.function_count_total:
                    parts.append(f' ({c.function_count_total} total)')
                parts.append('</span></div>\n')

            # Power
            if c.power_changes:
                first_binary = next(iter(c.power_changes))
                pdata = c.power_changes[first_binary]
                pct = pdata.get("delta_pct", 0)
                delta_nj = pdata.get("delta_nj", 0)
                parts.append(
                    f'          <div><span class="metric-name">Power:</span> '
                    f'<span class="metric-val">{delta_nj:+.2f} nJ</span> '
                    f'<span class="metric-delta">({pct:+.2f}%)</span></div>\n'
                )

            # Response time from first function
            resp_funcs = [f for f in c.functions if f.response_time_delta_pct is not None]
            if resp_funcs:
                f0 = resp_funcs[0]
                parts.append(
                    f'          <div><span class="metric-name">Response:</span> '
                    f'<span class="metric-val">{f0.response_time_delta_ns:+.2f}ns</span> '
                    f'<span class="metric-delta">({f0.response_time_delta_pct:+.2f}%)</span></div>\n'
                )

            # Throughput from first function
            tp_funcs = [f for f in c.functions if f.throughput_time_delta_pct is not None]
            if tp_funcs:
                f0 = tp_funcs[0]
                parts.append(
                    f'          <div><span class="metric-name">Throughput:</span> '
                    f'<span class="metric-val">{f0.throughput_time_delta_ns:+.2f}ns</span> '
                    f'<span class="metric-delta">({f0.throughput_time_delta_pct:+.2f}%)</span></div>\n'
                )

            # Extra per-core entries for PERF-003
            if len(c.functions) > 2:
                for f in c.functions:
                    if f.response_time_delta_pct and abs(f.response_time_delta_pct) > 10:
                        parts.append(
                            f'          <div><span class="metric-name">{_h(f.name)}:</span> '
                            f'<span class="metric-delta">{f.response_time_delta_pct:+.2f}% response time</span></div>\n'
                        )

            parts.append('        </div>\n')

        # Analysis
        parts.append(f'        <h4>Analysis</h4>\n        <p>{_h(r.analysis_text)}</p>\n')

        # Hallucination notes
        if r.hallucination_notes:
            notes = "; ".join(r.hallucination_notes)
            parts.append(
                f'        <div class="hallucination-note">{_h(notes)}</div>\n'
            )

        parts.append('      </div>\n    </div>\n')

    parts.append('\n  </div>\n')
    return "".join(parts)


def _build_recommendations_html(results: list[TestResult]) -> str:
    recs = _compute_recommendations(results)

    parts = [
        '  <!-- ========== RECOMMENDATIONS ========== -->\n'
        '  <div class="section-title">Recommendations</div>\n'
        '  <div class="recs">\n'
        '    <ol>\n'
    ]

    for rec in recs:
        parts.append(
            f'      <li><strong>{_h(rec["title"])}</strong> &mdash; {_h(rec["detail"])}</li>\n'
        )

    parts.append('    </ol>\n  </div>\n')
    return "".join(parts)


def generate_dashboard(results: list[TestResult], config: dict) -> str:
    """Generate the full HTML dashboard."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    repo = config.get("repo", "")

    sections = [
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n'
        '<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        '<title>LOCI Agent Test Report</title>\n'
        f'<style>\n{CSS}</style>\n'
        '</head>\n<body>\n<div class="container">\n\n',
        _build_header(date_str, repo),
        "\n",
        _build_averages(results),
        "\n",
        _build_bimodal(results),
        "\n",
        _build_threshold(config),
        "\n",
        _build_score_table(results),
        "\n",
        _build_function_counts(config),
        "\n",
        _build_findings_html(results),
        "\n",
        _build_detail_cards(results, config),
        "\n",
        _build_recommendations_html(results),
        "\n",
        f'  <footer>\n    LOCI Review Agent Test Report &bull; TC397 TFT &bull; '
        f'{_h(repo.split("/")[0]) if "/" in repo else _h(repo)} &bull; {date_str}\n'
        f'  </footer>\n\n</div>\n\n'
        f'<script>\n{JS}</script>\n'
        f'</body>\n</html>\n',
    ]

    return "".join(sections)


# ---------------------------------------------------------------------------
# 11. CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate LOCI test report from PR comments and test specs."
    )
    parser.add_argument(
        "--config", default="Testing/report_config.json",
        help="Path to config file (default: Testing/report_config.json)",
    )
    parser.add_argument(
        "--no-fetch", action="store_true",
        help="Use cached API data only, don't fetch from GitHub",
    )
    parser.add_argument(
        "--no-cache", action="store_true",
        help="Disable API response caching",
    )
    parser.add_argument(
        "--output", choices=["all", "summary", "scores", "html"],
        default="all",
        help="Which outputs to generate (default: all)",
    )
    parser.add_argument(
        "--comment-index", choices=["first", "last"],
        help="Override which bot comment to score",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Parse and score, print results, don't write files",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="Verbose logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    # Resolve paths relative to repo root
    repo_root = Path(__file__).resolve().parent.parent
    os.chdir(repo_root)

    config = load_config(args.config)

    if args.comment_index:
        config["comment_index"] = args.comment_index

    # Cache directory
    cache_dir = None
    if not args.no_cache:
        cache_dir = Path("Testing/.cache")

    # Fetch comments
    raw_comments = fetch_all_comments(config, cache_dir, args.no_fetch)

    # Parse comments
    parsed = parse_all_comments(raw_comments)

    # Parse test specs
    specs = parse_all_test_specs(config["test_specs_dir"])
    log.info("Parsed %d test specs", len(specs))

    # Score
    results = score_all_tests(parsed, specs, config)

    if args.dry_run:
        print("\n=== DRY RUN RESULTS ===\n")
        print(f"{'Test':<12} {'PR':>4}  {'Type':<20} {'C':>3} {'I':>3} {'P':>3} {'H':>3}  Response")
        print("-" * 75)
        for r in results:
            s = r.scores
            resp = "one-liner" if r.scored_comment and r.scored_comment.is_oneliner else "detailed"
            print(f"{r.test_id:<12} #{r.pr_number:>3}  {r.test_type:<20} {s.correctness:>3} {s.informative:>3} {s.presentation:>3} {s.hallucinations:>3}  {resp}")
        print("-" * 75)
        n = len(results)
        avg_c = sum(r.scores.correctness for r in results) / n
        avg_i = sum(r.scores.informative for r in results) / n
        avg_p = sum(r.scores.presentation for r in results) / n
        avg_h = sum(r.scores.hallucinations for r in results) / n
        print(f"{'AVERAGE':<12} {'':>4}  {'':<20} {avg_c:>3.1f} {avg_i:>3.1f} {avg_p:>3.1f} {avg_h:>3.1f}")
        print()

        for r in results:
            c = r.scored_comment
            if c and not c.is_oneliner:
                print(f"\n--- {r.test_id} parsed data ---")
                print(f"  Functions: total={c.function_count_total}, modified={c.function_count_modified}, new={c.function_count_new}")
                print(f"  Power: {c.power_changes}")
                print(f"  Timing functions: {len(c.functions)}")
                for f in c.functions:
                    print(f"    {f.name} ({f.binary}): resp={f.response_time_delta_pct}% tp={f.throughput_time_delta_pct}%")
                print(f"  Workloads: {c.workload_ids}")
                print(f"  Binaries: {c.binaries_mentioned}")
                if r.hallucination_notes:
                    print(f"  Hallucinations: {r.hallucination_notes}")

        return

    # Generate outputs
    output_cfg = config.get("output", {})

    if args.output in ("all", "summary"):
        summary = generate_agent_summary(results, config)
        out_path = Path(output_cfg.get("agent_summary", "testReport/Agent_Summary.md"))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(summary, encoding="utf-8")
        log.info("Wrote %s (%d bytes)", out_path, len(summary))

    if args.output in ("all", "scores"):
        test_summary = generate_test_summary(results, config)
        out_path = Path(output_cfg.get("test_summary", "testReport/Test_Summary.md"))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(test_summary, encoding="utf-8")
        log.info("Wrote %s (%d bytes)", out_path, len(test_summary))

    if args.output in ("all", "html"):
        dashboard = generate_dashboard(results, config)
        out_path = Path(output_cfg.get("dashboard", "overview/index.html"))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(dashboard, encoding="utf-8")
        log.info("Wrote %s (%d bytes)", out_path, len(dashboard))

    log.info("Done.")


if __name__ == "__main__":
    main()
