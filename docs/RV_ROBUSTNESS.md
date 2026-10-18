# RV sampling, season and stellar-activity robustness — synthetic study

**Status:** independent numerical diagnostics, not a planet detection, not a new observational result. Addresses a bounded part of [M2 / issue #5](https://github.com/Biswajit1999/open-exoplanet-discovery-lab/issues/5).

## Scientific questions and methods

1. **Spectral-window aliases.** The sampling window is $W(f)=|\sum_i w_i\exp(-2\pi i f(t_i-t_0))/\sum_i w_i|^2$, where $w_i=\sigma_i^{-2}$. Local maxima on a predeclared frequency grid indicate aliases due to observation times, *not* astronomical periodicities. Daily or annual peaks should not be mistaken for candidate planets.
2. **Leave-one-season-out peak stability.** A floating-mean, inverse-variance-weighted sinusoid is fitted at each trial period. Its normalized power is $1-\chi^2(P)/\chi^2_0$. The same fixed period grid is used for full and leave-one-season-out subsets. Peak jumps expose dependence on one season; stable peaks do **not** prove a planetary origin. No false-alarm probability is reported.
3. **Leave-one-season-out activity slope.** Weighted regression of RV against a contemporaneous activity proxy yields a slope and formal error, repeated after excluding each season. Formal errors assume independent, known RV uncertainties. Slopes share data and are correlated, so no independent-slope z-test is asserted. This is an association diagnostic, not evidence of causation.

**Units:** times in days (single consistent time system), RV and errors in m/s, activity indicator dimensionless. All inputs must be complete and finite; no silent row removal. Instrument zero-point offsets and red noise are deliberately *not* fitted. Use the established instrument-aware models for inference.

## Reproduce

```bash
python -m pip install -e .
python -m pip install matplotlib pytest
python -m pytest tests/test_rv_robustness.py -q
python scripts/analyze_rv_robustness.py --output-dir results/rv_robustness
```

Seed 20261018 creates 165 synthetic observations in three observing seasons, with a 12.7-day injected sinusoid, a 31-day activity proxy and heteroskedastic errors. The script writes `summary.json`, `window.csv`, `periodogram.csv`, and three optional plots. The CSV and JSON are deterministic; no real archive data are downloaded or modified.

## Limits and next steps

The window is a sampling diagnostic; the periodogram is not a calibrated detection statistic. An actual EPRV analysis requires a frozen input manifest, instrument offsets, stellar-activity proxies, null calibration under correlated noise, injection/recovery, and independent data holdouts. Avoid interpreting a lower residual RMS as evidence for a planet. Validate the floating-mean power against Astropy GLS in the full repository environment before integration with the shared analysis pipeline.
