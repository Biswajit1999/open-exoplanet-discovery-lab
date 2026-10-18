"""Independent, reproducible RV diagnostic stress tests.

Time units are days; velocities and their errors must use the same units
(e.g. m/s). This is a pre-inference diagnostic, NOT a planet detector.
No measurements are silently discarded. GLS uses a weighted floating-mean
sinusoid; its peak power is NOT a calibrated false-alarm probability.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np


@dataclass(frozen=True)
class WindowPeak:
    frequency_per_day: float
    period_days: float
    power: float


@dataclass(frozen=True)
class PeriodFit:
    best_period_days: float
    best_power: float
    periods_days: np.ndarray
    powers: np.ndarray


@dataclass(frozen=True)
class GroupPeriodSensitivity:
    full: PeriodFit
    omitted: dict[str, PeriodFit]
    relative_period_shifts: dict[str, float]


@dataclass(frozen=True)
class GroupActivitySensitivity:
    full_slope: float
    full_slope_error: float
    omitted_slopes: dict[str, float]
    omitted_slope_errors: dict[str, float]
    max_absolute_slope_shift: float
    sign_stable: bool


def _arrays(*values: Sequence[float], minimum: int = 5) -> tuple[np.ndarray, ...]:
    arr = tuple(np.asarray(v, dtype=float) for v in values)
    if not arr or any(a.ndim != 1 or a.shape != arr[0].shape for a in arr):
        raise ValueError("inputs must be matching one-dimensional arrays")
    if arr[0].size < minimum or not all(np.isfinite(a).all() for a in arr):
        raise ValueError(f"at least {minimum} complete, finite measurements are required")
    return arr


def _groups(groups: Sequence[str], size: int) -> np.ndarray:
    g = np.asarray(list(groups), dtype=str)
    if g.ndim != 1 or g.size != size or any(not str(x).strip() for x in g):
        raise ValueError("group labels must be non-empty and match the observations")
    if len(np.unique(g)) < 2:
        raise ValueError("at least two observing groups are required")
    return g


def window_alias_peaks(
    time_days: Sequence[float], error: Sequence[float],
    frequency_per_day: Sequence[float], *, max_peaks: int = 6,
) -> tuple[np.ndarray, list[WindowPeak]]:
    """Weighted sampling window |sum(w exp(-2πift))/sum(w)|².

    Peaks are local maxima on the SUPPLIED grid. The DC peak is excluded
    because it is not an alias. Peaks are not planet-period candidates.
    """
    t, e = _arrays(time_days, error)
    f = np.asarray(frequency_per_day, dtype=float)
    if np.any(e <= 0) or np.ptp(t) <= 0:
        raise ValueError("errors must be positive and time span nonzero")
    if f.ndim != 1 or f.size < 3 or not np.isfinite(f).all() or np.any(f <= 0) or np.any(np.diff(f) <= 0):
        raise ValueError("frequency grid must contain >=3 increasing positive finite values")
    if max_peaks < 1:
        raise ValueError("max_peaks must be positive")
    w = 1.0 / e**2
    w /= np.sum(w)
    # Chunk to prevent an O(n_times*n_frequencies) memory explosion.
    power = np.empty_like(f)
    for start in range(0, f.size, 512):
        sl = slice(start, min(start + 512, f.size))
        ph = 2.0 * np.pi * f[sl, None] * (t[None, :] - t[0])
        z = np.exp(-1j * ph) @ w
        power[sl] = np.minimum(1.0, np.abs(z)**2)
    local = np.flatnonzero((power[1:-1] >= power[:-2]) & (power[1:-1] >= power[2:])) + 1
    order = sorted(local.tolist(), key=lambda i: (-power[i], f[i]))[:max_peaks]
    return power, [WindowPeak(float(f[i]), float(1/f[i]), float(power[i])) for i in order]


def weighted_period_scan(
    time_days: Sequence[float], velocity: Sequence[float], error: Sequence[float],
    periods_days: Sequence[float],
) -> PeriodFit:
    """Floating-mean GLS-like power, chi² improvement over constant model.

    Uses a supplied, fixed period grid for comparable leave-group-out runs.
    A high peak is NOT automatically a significant planet detection.
    """
    t, y, e = _arrays(time_days, velocity, error, minimum=8)
    p = np.asarray(periods_days, dtype=float)
    if np.any(e <= 0) or np.ptp(t) <= 0:
        raise ValueError("positive errors and nonzero baseline required")
    if p.ndim != 1 or p.size < 3 or not np.isfinite(p).all() or np.any(p <= 0) or np.any(np.diff(p) <= 0):
        raise ValueError("periods must be positive, finite, strictly increasing")
    w = 1.0 / e
    yw = y * w
    mean = np.sum(y*w*w)/np.sum(w*w)
    chi0 = float(np.sum(((y-mean)*w)**2))
    if chi0 <= 1e-24:
        raise ValueError("constant signal has no estimable periodogram power")
    t0 = t - t[0]
    power = np.empty(p.size)
    for i, period in enumerate(p):
        phase = 2*np.pi*t0/period
        X = np.column_stack((np.ones_like(t0), np.sin(phase), np.cos(phase))) * w[:,None]
        if np.linalg.matrix_rank(X) < 3:
            power[i] = 0.0
            continue
        beta, *_ = np.linalg.lstsq(X, yw, rcond=None)
        chi = float(np.sum((yw-X@beta)**2))
        power[i] = float(np.clip(1.0-chi/chi0, 0.0, 1.0))
    index = int(np.argmax(power))
    return PeriodFit(float(p[index]), float(power[index]), p.copy(), power)


def leave_one_group_out_periodogram(
    time_days: Sequence[float], velocity: Sequence[float], error: Sequence[float],
    groups: Sequence[str], periods_days: Sequence[float],
) -> GroupPeriodSensitivity:
    """Check whether the highest weighted sinusoid peak depends on one era."""
    t, y, e = _arrays(time_days, velocity, error, minimum=12)
    g = _groups(groups, len(t))
    full = weighted_period_scan(t, y, e, periods_days)
    omitted: dict[str, PeriodFit] = {}
    shifts: dict[str, float] = {}
    for group in np.unique(g):
        keep = g != group
        if keep.sum() < 8 or len(np.unique(t[keep])) < 4:
            raise ValueError(f"too few measurements after excluding group {group}")
        fit = weighted_period_scan(t[keep], y[keep], e[keep], periods_days)
        omitted[str(group)] = fit
        shifts[str(group)] = abs(fit.best_period_days/full.best_period_days-1.0)
    return GroupPeriodSensitivity(full, omitted, shifts)


def _activity_fit(rv: np.ndarray, error: np.ndarray, proxy: np.ndarray) -> tuple[float,float]:
    if rv.size < 5 or np.ptp(proxy) <= 0 or np.any(error <= 0):
        raise ValueError("activity fit needs >=5 points, positive errors and variable proxy")
    w = 1/error
    x0 = float(np.average(proxy, weights=w*w))
    X = np.column_stack((np.ones(rv.size), proxy-x0)) * w[:,None]
    if np.linalg.matrix_rank(X) < 2:
        raise ValueError("activity fit is rank deficient")
    beta, *_ = np.linalg.lstsq(X, rv*w, rcond=None)
    cov = np.linalg.inv(X.T@X)  # known observational error; no residual scaling
    return float(beta[1]), float(np.sqrt(cov[1,1]))


def leave_one_group_out_activity(
    rv: Sequence[float], error: Sequence[float], proxy: Sequence[float],
    groups: Sequence[str],
) -> GroupActivitySensitivity:
    """Compare weighted activity slopes across excluded observing groups.

    Error bars assume independent, correctly specified RV uncertainties.
    Omitted slopes share data, so their differences are NOT independent z tests.
    """
    y, e, x = _arrays(rv, error, proxy, minimum=12)
    g = _groups(groups, len(y))
    full_slope, full_error = _activity_fit(y, e, x)
    slopes: dict[str,float] = {}
    errors: dict[str,float] = {}
    for group in np.unique(g):
        keep = g != group
        s, se = _activity_fit(y[keep], e[keep], x[keep])
        slopes[str(group)], errors[str(group)] = s, se
    signs = [np.sign(full_slope)] + [np.sign(s) for s in slopes.values()]
    return GroupActivitySensitivity(
        full_slope, full_error, slopes, errors,
        float(max(abs(s-full_slope) for s in slopes.values())),
        bool(all(sign == signs[0] and sign != 0 for sign in signs)),
    )
