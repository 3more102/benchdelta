# BenchDelta

**Faster, slower, or too soon to tell?**

BenchDelta is a local Codex plugin that turns matched before-and-after
benchmark trials into an uncertainty chart and a concise decision table.
It separates meaningful gains and regressions from changes within a
practical band, inconclusive runs, and insufficient samples.

## Install locally

[Download the BenchDelta v0.1 ZIP](https://raw.githubusercontent.com/3more102/benchdelta/main/downloads/BenchDelta_Codex_Plugin_v0.1.zip) and unzip it. From the extracted directory:

```sh
codex plugin marketplace add .
codex plugin add benchdelta@benchdelta-lab
```

Open a new Codex session and ask: **“Use $benchdelta to compare my matched
benchmark runs. Show the uncertainty and what I should measure next.”**

## Try the synthetic demo

Open `demo/example-output/report.html` in a browser. All five outcomes appear
in the example. To regenerate it with Python 3.10+:

```sh
python plugins/benchdelta/skills/benchdelta/scripts/compare.py demo/paired-runs.json new-report
python -m unittest discover -s tests -v
```

The tool reads your paired data and produces HTML and JSON without running
your project or accessing the network. Match trials by experimental design,
not by row order. The nominal 95% interval applies per benchmark, assumes
independent representative pairs, and does not justify conclusions across
all workloads or hardware. The practical band should be chosen before
looking at the outcome. Demo measurements are synthetic.
