# Input

One JSON object: `{"title":"...","practical_pct":3,"cases":[...]}`.
Each case: `{"name":"...","unit":"ms","direction":"lower","pairs":[["T01",120,100],...]}`.
A pair is `[unique trial ID, baseline, candidate]`. Directions: `lower`
or `higher`. Supply 1–12 cases, each with 1–256 finite positive pairs,
and set a practical threshold from 0.01% through 100%. At least 12 valid
pairs in a case are required for a decision.

# Method

Convert each pair to a favorable signed log ratio, `log(baseline/candidate)`
for lower-is-better, or its sign reverse for higher-is-better. Take the median
on that scale. The displayed favorable factor is its exponential; 1× means
no change. The practical band is reciprocal: a 5% threshold gives
`1/1.05×` to `1.05×`.

For each case with at least 12 pairs, construct a two-sided exact binomial
order-statistic interval for the population median. Sort the log ratios.
Choose the largest integer `k ≥ 1` with
`2 * P(Binomial(n, 0.5) <= k-1) <= 0.05`. Use the k-th lowest and
k-th highest observations. This is a conservative nominal 95% interval
for an independently sampled, representative set of matched pairs;
rounding and ties can make it wider in coverage terms. No normality
assumption, cross-case correction, or treatment of dependence is included.

- Entire interval beyond the upper/lower threshold: improvement/regression.
- Entire interval inside the band: within practical band.
- Otherwise: inconclusive. Fewer than 12 pairs: insufficient pairs.
- Decisions compare exact ratios of the parsed numbers' decimal representations
  against the reciprocal boundaries. The boundaries themselves are within the
  band; the log plot and compact display are approximate.

Outputs: `report.html` and `summary.json`. The plot uses a logarithmic
scale; the shaded band shows the practical threshold. Numbers in the demo
are synthetic.
