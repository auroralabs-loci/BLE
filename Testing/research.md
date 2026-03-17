# BLE CC2340R5 Performance Testing Knowledge Base

## Platform: TI SimpleLink CC2340R5 (LP_EM_CC2340R5)

This document serves as a knowledge base for designing test code that creates
measurable performance differences between compiled BLE binaries on the TI CC2340R5.

**Core:** ARM Cortex-M33, up to 48 MHz
**Toolchain:** TI Clang (`tiarmclang`)
**RTOS:** FreeRTOS / NoRTOS
**SDK:** SimpleLink Low-Power F3 SDK

---

## Key Performance Factors (TBD — populate as experiments run)

### Response Time Contributors
- BLE stack event handling latency
- RTOS task scheduling overhead
- Flash wait states (SRAM vs flash execution)
- DMA vs CPU-copy tradeoffs
- Cache behavior (instruction/data cache configuration)

### Power Factors
- RF transmit/receive duty cycle
- Active vs sleep mode transitions
- Peripheral clock gating
- DCDC converter efficiency at different load levels

### Code Delta Patterns to Test
- Adding/removing `__attribute__((noinline))` functions
- Volatile vs non-volatile working arrays
- Stack-intensive vs BSS-backed computation
- Interrupt handler complexity
- BLE connection interval and event overhead

---

## Notes
_Populate this document as experiments reveal platform-specific behavior._
_Reference the tc397_tft research.md for methodology patterns that transfer across platforms._
