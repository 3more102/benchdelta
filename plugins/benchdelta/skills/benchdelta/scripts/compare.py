"""Analyze paired benchmark measurements without running benchmark commands."""
import argparse
from collections import Counter
from contextlib import suppress
from html import escape
import json
import math
from pathlib import Path
from statistics import median

STATES = ("Improvement", "Regression", "Within band", "Inconclusive", "Insufficient pairs")
COLORS = dict(zip(STATES, ("#087048", "#a82d48", "#3c51a8", "#775307", "#43526b")))


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def fields(obj, expected):
    if not isinstance(obj, dict) or set(obj) != set(expected.split()):
        raise ValueError("Invalid fields: expected " + expected)


def label(value, n):
    return isinstance(value, str) and 0 < len(value) <= n and value.isprintable() and bool(value.strip())


def valid_number(x, lo, hi):
    return type(x) in (float, int) and lo <= x <= hi


def rank(n):
    # 2 * tail <= 0.05, evaluated as integers, with no floating-point rounding.
    subtotal = 0
    accepted = 0
    for i in range(n//2):
        subtotal += math.comb(n, i)
        if 40*subtotal > 2**n:
            break
        accepted = i+1
    return accepted


def decision(bounds, margin):
    if bounds is None:
        return "Insufficient pairs"
    lo, hi = bounds
    if lo > margin:
        return "Improvement"
    if hi < -margin:
        return "Regression"
    if lo >= -margin and hi <= margin:
        return "Within band"
    return "Inconclusive"


def analyze(data):
    fields(data, "title practical_pct cases")
    if not label(data["title"], 110) or not valid_number(data["practical_pct"], .01, 100):
        raise ValueError("Use a title and a practical percent between 0.01 and 100")
    cases = data["cases"]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 12:
        raise ValueError("Use between one and twelve cases")
    margin = math.log1p(data["practical_pct"]/100)
    result = []
    names = set()
    for case in cases:
        fields(case, "name unit direction pairs")
        name, unit, direction, pairs = (case[k] for k in ("name","unit","direction","pairs"))
        if (not label(name, 65) or name in names or not label(unit, 20)
                or direction not in ("lower","higher") or not isinstance(pairs, list) or not 1 <= len(pairs) <= 256):
            raise ValueError("Invalid case title, unit, direction or number of pairs")
        names.add(name)
        values, baseline, candidate, ids = [], [], [], set()
        for pair in pairs:
            if not isinstance(pair, list) or len(pair) != 3:
                raise ValueError("Pairs must be [id, baseline, candidate]")
            key, start, end = pair
            if (not label(key, 65) or key in ids or
                    not all(valid_number(v, 1e-100, 1e100) for v in (start,end))):
                raise ValueError("Each pair needs a unique ID and two positive finite measurements")
            ids.add(key)
            baseline.append(start)
            candidate.append(end)
            ratio = math.log(start/end)
            values.append(ratio if direction=="lower" else -ratio)
        n=len(values)
        values.sort()
        k=rank(n) if n>=12 else 0
        bounds=(values[k-1],values[-k]) if k else None
        value=median(values)
        result.append(dict(name=name,unit=unit,direction=direction,pairs=n,baseline_median=median(baseline),
                           candidate_median=median(candidate),factor=math.exp(value),
                           interval=None if bounds is None else [math.exp(v) for v in bounds],
                           status=decision(bounds, margin), log_factor=value, log_interval=bounds,
                           interval_rank=k or None))
    return {"title":data["title"],"practical_pct":data["practical_pct"],"log_margin":margin,
            "method":"Paired median log-ratio, exact binomial order-statistic interval (at least nominal 95% per case)",
            "cases":result}


def fmt(x):
    return f"{x:.4g}"


def chart(row, scale, margin):
    xx=lambda v: 205 + 189*v/scale
    l,r=xx(-margin),xx(margin)
    zero=xx(0)
    iv=row["log_interval"]
    point=xx(row["log_factor"])
    interval="" if iv is None else f'<line x1="{xx(iv[0]):.3f}" y1="25" x2="{xx(iv[1]):.3f}" y2="25" stroke="{COLORS[row["status"]]}" stroke-width="5" stroke-linecap="round"/>'
    return (f'<svg viewBox="0 0 410 50" aria-hidden="true"><rect x="{l:.3f}" y="8" width="{r-l:.3f}" height="34" rx="3" fill="#dddafa"/>'
            f'<line x1="{zero}" y1="5" x2="{zero}" y2="45" stroke="#56537a" stroke-width="1.5"/>'
            f'{interval}<circle cx="{point:.3f}" cy="25" r="5" fill="{COLORS[row["status"]]}" stroke="white" stroke-width="1.3"/></svg>')


def html(result):
    cases=result["cases"]
    margin=result["log_margin"]
    scale=max([margin]+[abs(v) for row in cases for v in [row["log_factor"],*(row["log_interval"] or [])]])*1.08
    count=Counter(r["status"] for r in cases)
    cards="".join(f'<div class="badge"><strong style="color:{COLORS[key]}">{count[key]}</strong>{key}</div>' for key in STATES)
    rows=[]
    for row in cases:
        unit=escape(row["unit"])
        interval="Not estimated" if row["interval"] is None else "–".join(fmt(x)+"×" for x in row["interval"])
        rows.append(f'<tr><th scope="row">{escape(row["name"])}<small>{row["pairs"]} matched pairs · {row["direction"]} is better</small></th>'
          f'<td>{fmt(row["baseline_median"])} {unit} → {fmt(row["candidate_median"])} {unit}</td>'
          f'<td><strong>{fmt(row["factor"])}×</strong><small>{interval}</small></td>'
          f'<td><span class="status" style="color:{COLORS[row["status"]]}">{row["status"]}</span></td>'
          f'<td class="plot">{chart(row,scale,margin)}</td></tr>')
    title=escape(result["title"])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · BenchDelta</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2f4fc;color:#232445;font:16px system-ui;line-height:1.5}}main{{max-width:1240px;margin:auto;padding:26px 20px 50px}}
header{{background:#241c59;color:white;padding:35px;border-radius:23px}}header p{{color:#ddd8ff}}h1{{font-size:clamp(30px,6vw,52px);margin:10px 0}}
.eyebrow{{font-size:.8rem;letter-spacing:.18em;color:#b9abff;font-weight:800}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin:20px 0}}
.badge,section{{background:white;border:1px solid #dcdcf1;border-radius:14px;padding:16px}}
.badge strong{{font-size:1.8rem;display:block}}section h2{{margin:.2em 0}}.muted,small{{color:#535777}}small{{display:block;margin-top:4px}}
.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;min-width:810px}}th,td{{padding:13px 9px;text-align:left;border-bottom:1px solid #e2e5f2}}
thead{{background:#eceafa}}.plot{{min-width:240px;width:33%}}.plot svg{{display:block;width:100%}}.status{{font-weight:800}}
</style></head><body><main><header><div class="eyebrow">BENCHDELTA / PAIRED COMPARISON</div><h1>{title}</h1>
<p>Faster, slower, or too soon to tell?</p></header><div class="cards">{cards}</div>
<section><h2>Benchmark results</h2><p class="muted">Dot: median favorable factor. Line: per-case 95% interval. Shaded region: ± practical band on the log scale ({fmt(result["practical_pct"])}% factor threshold). The center line is 1×.</p>
<div class="scroll"><table><thead><tr><th scope="col">Scenario</th><th scope="col">Baseline → candidate medians</th><th scope="col">Factor &amp; interval</th><th scope="col">Decision</th><th scope="col">Shared log scale</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p class="muted">Factors above 1× favor the candidate. Ratios are paired; individual medians are descriptive and need not reproduce the paired factor. Inconclusive does not mean equivalent. Conclusions are per case and depend on representative, independent pairs.</p>
</section></main></body></html>"""


def write_reports(result, destination):
    # Render both before creating an output directory, then remove only the
    # files this call created if an I/O failure leaves the report incomplete.
    contents = {
        "summary.json": json.dumps(result, indent=2, allow_nan=False) + "\n",
        "report.html": html(result),
    }
    destination.mkdir()
    created = []
    try:
        for name, text in contents.items():
            path = destination / name
            with path.open("x", encoding="utf-8") as stream:
                created.append(path)
                stream.write(text)
    except BaseException:
        for path in reversed(created):
            with suppress(OSError):
                path.unlink()
        with suppress(OSError):
            destination.rmdir()
        raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    try:
        with args.input.open("rb") as f:
            raw=f.read(262145)
        if len(raw)>262144:
            raise ValueError("Input exceeds 256 KiB")
        result=analyze(json.loads(raw,object_pairs_hook=unique))
        write_reports(result, args.out)
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"BenchDelta: {e}\n")
    for row in result["cases"]:
        print(f'{row["name"]}: {row["status"]} ({fmt(row["factor"])}×, {row["pairs"]} pairs)')


if __name__=="__main__":
    main()
