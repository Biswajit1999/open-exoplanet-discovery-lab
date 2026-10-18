"""Generate seeded RV alias/era/activity diagnostics; SYNTHETIC ONLY.

Run after installing the repository (pip install -e .) and matplotlib:
    python scripts/analyze_rv_robustness.py --output-dir results/rv_robustness
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from exolab.rv_robustness import (
    leave_one_group_out_activity, leave_one_group_out_periodogram,
    window_alias_peaks,
)


def run(output_dir: Path) -> dict:
    rng = np.random.default_rng(20261018)
    # Three seasons with quasi-nightly sampling: intentionally alias-prone.
    t = np.concatenate([
        year*365.25 + np.sort(rng.choice(85, size=55, replace=False)
                                   + rng.uniform(-0.15, 0.15, 55))
        for year in range(3)
    ])
    group = np.repeat(['season-1','season-2','season-3'],55)
    error = rng.uniform(0.35, 0.65, t.size)  # m/s
    proxy = np.sin(2*np.pi*t/31.0+0.7) + rng.normal(0,0.12,t.size)
    rv = (1.7*np.sin(2*np.pi*t/12.7+0.3) + 0.55*proxy
          + rng.normal(0,error))
    freq = np.linspace(0.003,1.4,1800)
    periods = np.linspace(8,20,450)
    power, peaks = window_alias_peaks(t,error,freq)
    period = leave_one_group_out_periodogram(t,rv,error,group,periods)
    activity = leave_one_group_out_activity(rv,error,proxy,group)
    output_dir.mkdir(parents=True,exist_ok=True)
    with (output_dir/'window.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['frequency_per_day','window_power'])
        w.writerows(zip(freq,power))
    with (output_dir/'periodogram.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f);w.writerow(['period_days','full_power']+['omit_'+g for g in period.omitted])
        w.writerows(zip(periods,period.full.powers,*[p.powers for p in period.omitted.values()]))
    result = {
        'data_class':'synthetic numerical demonstration; not an observational detection',
        'seed':20261018,'n_observations':int(t.size),
        'time_unit':'days','velocity_unit':'m/s',
        'injected_planet_period_days':12.7,'injected_planet_semi_amplitude_m_s':1.7,
        'injected_activity_slope_m_s_per_proxy_unit':0.55,
        'window_alias_peaks':[vars(p) for p in peaks],
        'full_best_period_days':period.full.best_period_days,
        'full_best_power':period.full.best_power,
        'leave_season_out_best_period_days':{k:v.best_period_days for k,v in period.omitted.items()},
        'relative_period_shifts':period.relative_period_shifts,
        'activity_slope':activity.full_slope,
        'activity_slope_formal_error':activity.full_slope_error,
        'leave_season_out_activity_slopes':activity.omitted_slopes,
        'activity_slope_sign_stable':activity.sign_stable,
        'limitations':['no FAP calibration','floating-mean single sinusoid only',
                       'correlated noise not modelled','season exclusion reduces sample size',
                       'activity slope is descriptive and not causal'],
    }
    (output_dir/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(8,4))
        ax.plot(freq,power);ax.set(xlabel='Frequency (day$^{-1}$)',ylabel='Weighted spectral-window power',title='Synthetic sampling aliases')
        fig.tight_layout();fig.savefig(output_dir/'window.png',dpi=150);plt.close(fig)
        fig,ax=plt.subplots(figsize=(8,4))
        ax.plot(periods,period.full.powers,label='all seasons')
        for k,v in period.omitted.items(): ax.plot(periods,v.powers,label='omit '+k,alpha=.7)
        ax.set(xlabel='Trial period (days)',ylabel='Weighted sinusoid power',title='Leave-one-season-out periodogram')
        ax.legend();fig.tight_layout();fig.savefig(output_dir/'periodogram.png',dpi=150);plt.close(fig)
        fig,ax=plt.subplots(figsize=(8,4))
        labels=['all']+list(activity.omitted_slopes)
        values=[activity.full_slope]+list(activity.omitted_slopes.values())
        errs=[activity.full_slope_error]+list(activity.omitted_slope_errors.values())
        ax.errorbar(labels,values,yerr=errs,fmt='o');ax.set(ylabel='Activity slope (m/s per proxy unit)',title='Activity regression sensitivity')
        fig.tight_layout();fig.savefig(output_dir/'activity.png',dpi=150);plt.close(fig)
    except ImportError:
        pass  # Figures are optional; CSV and JSON are always produced.
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-dir',type=Path,default=Path('results/rv_robustness'))
    print(json.dumps(run(parser.parse_args().output_dir),indent=2))
