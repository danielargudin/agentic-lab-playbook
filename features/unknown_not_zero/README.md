# unknown_not_zero

**Problem.** A dashboard that prints `0` for "we could not measure it" tells a lie in the most believable way. Stale or untraceable numbers do the same. See ADR 0009.

**What it does.** A tiny reporting helper. A missing value prints `UNKNOWN`, never `0`. A number with no source prints as `UNSOURCED`. Every sourced number shows its source and as-of time. Totals over incomplete data print as a floor, `>= 7 (+1 UNKNOWN)`, never as an exact sum. A genuine measured zero with a source still prints `0`.

**How we use it.** Every status report and sales or reach summary goes through it, so "no data yet" cannot be mistaken for "no sales".

**Adopt.**
```python
from unknown_not_zero import Metric, render_table, total
ms = [Metric("orders", 0, "shop export", "2026-01-01"), Metric("views")]
print(render_table(ms)); print(total(ms))
```
The CLI takes a JSON list of `{name, value, source, as_of, unit}`.

Test: `python test_unknown_not_zero.py`
