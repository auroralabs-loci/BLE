#!/usr/bin/env python3
"""
Compare LOCI preflight predictions against post-edit measurements
for the 16 combo evals.

Usage:
    python compare_results.py \\
        --preflight C:\\Users\\melisa\\BLE\\preflight_results.md \\
        --postedit  C:\\Users\\melisa\\BLE\\post_edit_results.md \\
        --out       C:\\Users\\melisa\\BLE\\comparison.md

Reads two markdown files where each section starts with
    ## combo-N: <function_name>
and contains a LOCI report. Extracts the key numbers, aligns by
combo id, and writes a side-by-side table plus a divergence summary.
"""

import argparse
import re
import sys
from pathlib import Path

SECTION_RE = re.compile(r"^##\s+(combo-\d+):\s*(\S+)", re.MULTILINE)

# Patterns to pull the headline numbers out of a LOCI report.
EXEC_FIT_RE = re.compile(r"Execution fit:\s*([^\n]+)", re.IGNORECASE)
VERDICT_RE  = re.compile(r"Verdict:\s*([^\n]+)", re.IGNORECASE)

# Numeric fields commonly emitted by preflight / post-edit conclusion tables.
# Tweak these regexes if the report format changes.
TIMING_RE  = re.compile(r"(?:worst[\s-]*path|timing|cycles?)[^\n|]*[|:\s]+([+-]?\d+(?:\.\d+)?\s*(?:ns|us|cycles?|%)?)", re.IGNORECASE)
STACK_RE   = re.compile(r"stack[^\n|]*[|:\s]+([+-]?\d+(?:\.\d+)?\s*(?:bytes?|B|%)?)", re.IGNORECASE)
ENERGY_RE  = re.compile(r"energy[^\n|]*[|:\s]+([+-]?\d+(?:\.\d+)?\s*(?:uWs|nJ|uJ|%)?)", re.IGNORECASE)
ROM_RE     = re.compile(r"(?:rom|flash|code)[^\n|]*[|:\s]+([+-]?\d+(?:\.\d+)?\s*(?:bytes?|B|%)?)", re.IGNORECASE)


def parse_sections(text):
    """Return dict {combo_id: {"function": str, "body": str}}."""
    sections = {}
    matches = list(SECTION_RE.finditer(text))
    for i, m in enumerate(matches):
        combo_id, fn = m.group(1), m.group(2)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[combo_id] = {"function": fn, "body": text[start:end].strip()}
    return sections


def first(pattern, body):
    m = pattern.search(body)
    return m.group(1).strip() if m else "-"


def extract_metrics(body, kind):
    """kind: 'preflight' or 'postedit'"""
    headline = first(EXEC_FIT_RE if kind == "preflight" else VERDICT_RE, body)
    return {
        "headline": headline,
        "timing":   first(TIMING_RE, body),
        "stack":    first(STACK_RE, body),
        "energy":   first(ENERGY_RE, body),
        "rom":      first(ROM_RE, body),
    }


def diverged(pre, post):
    """Heuristic: flag when preflight said clean but post-edit says otherwise,
    or when sign of delta differs."""
    if pre["headline"] == "-" or post["headline"] == "-":
        return "incomplete"
    pre_clean  = re.search(r"\b(pass|fit|ok|clean|negligible)\b", pre["headline"], re.I)
    post_clean = re.search(r"\b(pass|fit|ok|clean|negligible|no regression)\b", post["headline"], re.I)
    if bool(pre_clean) != bool(post_clean):
        return "yes"
    return "no"


def render(rows, out_path):
    lines = []
    lines.append("# LOCI Preflight vs Post-Edit Comparison\n")
    lines.append(f"Total functions compared: {len(rows)}\n")

    diverged_rows = [r for r in rows if r["diverged"] == "yes"]
    incomplete_rows = [r for r in rows if r["diverged"] == "incomplete"]
    aligned_rows = [r for r in rows if r["diverged"] == "no"]

    lines.append(f"- Aligned (preflight matched post-edit): **{len(aligned_rows)}**")
    lines.append(f"- Diverged (preflight verdict disagreed with post-edit): **{len(diverged_rows)}**")
    lines.append(f"- Incomplete (one side missing data): **{len(incomplete_rows)}**\n")

    lines.append("## Side-by-side\n")
    lines.append("| ID | Function | Preflight (predicted) | Post-Edit (measured) | Timing pre→post | Stack pre→post | Energy pre→post | ROM pre→post | Match |")
    lines.append("|----|----------|----------------------|----------------------|-----------------|----------------|-----------------|--------------|-------|")
    for r in rows:
        lines.append(
            f"| {r['id']} | `{r['function']}` "
            f"| {r['pre']['headline']} | {r['post']['headline']} "
            f"| {r['pre']['timing']} → {r['post']['timing']} "
            f"| {r['pre']['stack']} → {r['post']['stack']} "
            f"| {r['pre']['energy']} → {r['post']['energy']} "
            f"| {r['pre']['rom']} → {r['post']['rom']} "
            f"| {r['diverged']} |"
        )

    if diverged_rows:
        lines.append("\n## Divergences worth investigating\n")
        for r in diverged_rows:
            lines.append(f"### {r['id']}: `{r['function']}`")
            lines.append(f"- Preflight said: **{r['pre']['headline']}**")
            lines.append(f"- Post-Edit measured: **{r['post']['headline']}**")
            lines.append(f"- Timing: predicted {r['pre']['timing']}, measured {r['post']['timing']}")
            lines.append(f"- Stack:  predicted {r['pre']['stack']}, measured {r['post']['stack']}")
            lines.append("")

    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preflight", required=True, help="path to preflight_results.md")
    ap.add_argument("--postedit",  required=True, help="path to post_edit_results.md")
    ap.add_argument("--out",       required=True, help="path to write comparison.md")
    args = ap.parse_args()

    pre_text  = Path(args.preflight).read_text(encoding="utf-8")
    post_text = Path(args.postedit).read_text(encoding="utf-8")

    pre_secs  = parse_sections(pre_text)
    post_secs = parse_sections(post_text)

    all_ids = sorted(
        set(pre_secs) | set(post_secs),
        key=lambda s: int(s.split("-")[1]),
    )

    rows = []
    for cid in all_ids:
        pre  = pre_secs.get(cid,  {"function": "-", "body": ""})
        post = post_secs.get(cid, {"function": "-", "body": ""})
        fn   = pre["function"] if pre["function"] != "-" else post["function"]
        pre_m  = extract_metrics(pre["body"],  "preflight")
        post_m = extract_metrics(post["body"], "postedit")
        rows.append({
            "id": cid,
            "function": fn,
            "pre":  pre_m,
            "post": post_m,
            "diverged": diverged(pre_m, post_m),
        })

    render(rows, args.out)
    print(f"Wrote {args.out}")
    print(f"  Aligned:    {sum(1 for r in rows if r['diverged'] == 'no')}")
    print(f"  Diverged:   {sum(1 for r in rows if r['diverged'] == 'yes')}")
    print(f"  Incomplete: {sum(1 for r in rows if r['diverged'] == 'incomplete')}")


if __name__ == "__main__":
    sys.exit(main())
