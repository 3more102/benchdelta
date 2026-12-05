---
name: benchdelta
description: >-
  Compare repeated matched baseline and candidate benchmark measurements.
  Separate meaningful improvements and regressions from small or uncertain
  changes, and generate an evidence-first report. Use for timing, throughput,
  memory, or similarly positive metrics; not for single-run speed claims.
---

# BenchDelta

Start from matched observations, not the fastest run or a cherry-picked chart.

1. Confirm what was paired and why: same workload, host, units, measurement window, and comparable settings. Pair by genuine trial IDs or experimental blocks; do not zip independent samples by position. Ask for missing metadata, or label the comparison not assessed if no valid pairing exists.
2. Define which direction is better and an application-relevant practical threshold before looking at the outcome. Retain all valid pairs. Track measurement exclusions separately with their reasons; never remove points because they make the result less convincing.
3. Read [the input and interpretation contract](references/method.md). Put the paired measurements in that format and run `scripts/compare.py INPUT.json NEW_REPORT_DIRECTORY`. The script reads local data, does not run project code, and makes no network calls.
4. Explain the point estimate, observed uncertainty and practical decision together. A 1.10× favorable factor means a 10% larger favorable ratio, not necessarily 10% less elapsed time. “Inconclusive” is neither “no difference” nor a regression. The interval does not validate the experiment, fix thermal drift or establish a mechanism. For multiple scenarios, describe classifications as per-scenario, not as a family-wide guarantee.
5. Deliver the HTML and JSON report. Suggest one next measurement for inconclusive results. Do not publish claims or share private benchmarks without approval.
