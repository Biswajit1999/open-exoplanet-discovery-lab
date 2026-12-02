# SPORES-HWO finite-grid censoring audit — 2026-12-02

## Question and literature

Does excluding unbracketed detection thresholds materially change the reported median K50? Literature search (2026-12-02): "SPORES HWO II 2025 AJ 170 343 radial velocity sensitivity injection recovery". Harada et al. (2025), [AJ 170, 343](https://doi.org/10.3847/1538-3881/ae0b62), [ADS](https://ui.adsabs.harvard.edu/abs/2025AJ....170..343H/abstract), and [arXiv preprint](https://arxiv.org/abs/2409.10679) establish companion sensitivity from archival Doppler observations. [CDS catalogue](https://vizier.cfa.harvard.edu/viz-bin/w/VizieR-3?-source=J%2FAJ%2F170%2F343) documents the RV and HZ tables. This audit concerns the repository's own derived injection outputs, not a new companion search or a claim of literature novelty.

## Method

Use all 130 model-target rows (26 stars, five models) in the frozen release, with the original 0.25–20 times published K50 amplitude grid. Treat bracketed estimates as point values, left-censored values as intervals [0, 0.25 published K50], and right-censored values as [20 published K50, infinity]. The median is monotonic in each coordinate, so medians of lower and upper endpoints bound the sample median conditional on these intervals. Stratify descriptively by full reference instrument count (2–4 versus >=5); never reassign strata after removing an instrument. These are identification bounds, not confidence intervals, and ignore uncertainty in injection estimates and possible nonmonotonic recovery. The strata are exploratory, not causal or preregistered.

Input: [target_k50_k90.csv](../results/spores_hwo_robustness_2026-10-12/target_k50_k90.csv), Git blob a4eec2fea2afced14e987c3618859ca03772fb45; release checksum manifest lists SHA256 0e258da5a74b1b4ea254e4dd70a8776ce745f898e937a0bb3638457853373309 (not independently recomputed in this run). Configuration blob 7a66904e7dcbad4b67d25e26a07d8855099f114f. Original public RV observations underlie these derived results; no new raw observations or injection simulations were acquired or executed.

## Results (m/s)

| Model | All 26 median bounds | 2–4 instruments (18) | >=5 instruments (8) | Bracketed / 26 |
|---|---:|---:|---:|---:|
| Global white circular | 4.160 | 12.210–119.060 | 2.977 | 17 |
| Instrument white circular | 1.775 | 1.859 | 1.458 | 24 |
| Instrument correlated circular | 1.838 | 2.045 | 1.473 | 24 |
| Instrument correlated eccentric | 1.984 | 2.323 | 1.617 | 24 |
| Leave dominant correlated circular | 2.354 | 2.719 | 1.846 | 25 |

The global model has eight right-censored and one left-censored target. Its all-target median is 4.16 m/s, versus the previously reported bracketed-only median 2.077 m/s. The reference all-target median is 1.8375 m/s versus bracketed-only 1.80 m/s. The ratio of all-target medians is approximately 2.26; this is NOT the median paired ratio. The lower-coverage stratum has seven right-censored global-model targets and a broad median interval. The global model deliberately omits instrument zero points; this is a model-adequacy diagnostic, not an estimate of achievable survey precision. Instrument count is confounded with cadence, baseline, target properties and instrument offsets.

## Reproduce

Run this standard-library Python snippet from the repository root. The equivalent endpoint calculation was executed in JavaScript on all 130 rows; Python execution and remote CI for this documentation change are not verified at commit time.

```python
import csv
from statistics import median
from collections import Counter
from pathlib import Path

path = Path("results/spores_hwo_robustness_2026-10-12/target_k50_k90.csv")
with path.open(newline="") as f:
    rows = list(csv.DictReader(f))
ref = {r["target"]: int(r["n_instruments"]) for r in rows
       if r["model"] == "instrument_correlated_circular"}
assert len(ref) == 26 and len(rows) == 130
assert len({(r["target"], r["model"]) for r in rows}) == 130

def interval(r):
    status = r["k50_status"]
    if status == "bracketed":
        k = float(r["k50_mps"])
        return k, k
    p = float(r["published_k50_mps"])
    if status == "left_censored_at_grid":
        return 0.0, 0.25 * p
    if status == "right_censored_above_grid":
        return 20 * p, float("inf")
    raise ValueError(status)

for model in sorted({r["model"] for r in rows}):
    for label, keep in [("all", lambda n: True),
                        ("2-4", lambda n: n <= 4),
                        ("5+", lambda n: n >= 5)]:
        group = [r for r in rows if r["model"] == model
                 and keep(ref[r["target"]])]
        bounds = [interval(r) for r in group]
        print(model, label, len(group),
              Counter(r["k50_status"] for r in group),
              median(x[0] for x in bounds),
              median(x[1] for x in bounds))
```

Next: audit recovery curves for nonmonotonicity and repeat with more orbital draws and an expanded amplitude grid before manuscript inference. AI-assisted analysis; scientific review required.
