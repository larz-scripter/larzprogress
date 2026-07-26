# Changelog

## 0.1.0
First release. Pure Python, zero dependencies.
- progress(iterable): wraps a loop with a live bar (percent, count, rate, ETA,
  elapsed); infers total from len() when possible.
- ProgressBar (manual update/close, context manager, throttled render,
  injectable clock/stream); Spinner for unknown-length tasks.
- Auto-silent on non-TTY output (no escape/CR spam in logs/pipes). 13 tests.
