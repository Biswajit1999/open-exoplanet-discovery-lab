"""Deterministic numerical and input-contract checks for RV diagnostics."""
import numpy as np
import pytest

from exolab.rv_robustness import (
    window_alias_peaks, weighted_period_scan,
    leave_one_group_out_periodogram, leave_one_group_out_activity,
)


def fixture():
    rng = np.random.default_rng(20261018)
    t = np.sort(rng.uniform(0, 180, 150))
    e = np.full(t.size, 0.18)
    activity = np.sin(2*np.pi*t/27.0)
    rv = 2.1*np.sin(2*np.pi*t/13.2+0.4)+0.6*activity+rng.normal(0,e)
    groups = np.where(t<60,'early',np.where(t<120,'middle','late'))
    return t,rv,e,activity,groups


def test_window_unit_day_sampling_has_daily_alias():
    t = np.arange(40.0)
    f = np.linspace(0.8,1.2,401)
    power,peaks = window_alias_peaks(t,np.ones_like(t),f)
    assert abs(peaks[0].frequency_per_day-1)<1e-10
    assert np.isclose(peaks[0].power,1.0,atol=1e-12)
    assert np.all((power>=0)&(power<=1+1e-12))


def test_window_weights_scale_invariant():
    t=np.array([0.,0.8,2.1,4.7,5.4,7.3])
    e=np.array([1.,2.,1.,3.,1.,2.])
    f=np.linspace(.03,.7,100)
    a,_=window_alias_peaks(t,e,f)
    b,_=window_alias_peaks(t,7*e,f)
    assert np.allclose(a,b,atol=1e-13)


@pytest.mark.parametrize('frequency',[np.array([0.,.2,.3]),np.array([.2,.1,.3]),np.array([.1,np.nan,.3])])
def test_window_rejects_bad_frequency(frequency):
    with pytest.raises(ValueError):
        window_alias_peaks(np.arange(5.),np.ones(5),frequency)


def test_window_rejects_invalid_errors():
    with pytest.raises(ValueError):
        window_alias_peaks(np.arange(5.),np.array([1.,1.,0.,1.,1.]),np.linspace(.1,1,20))


def test_weighted_scan_recovers_synthetic_period():
    t,y,e,_,_=fixture()
    periods=np.linspace(10,17,500)
    result=weighted_period_scan(t,y,e,periods)
    assert abs(result.best_period_days-13.2)<0.12
    assert result.best_power>0.7
    assert np.all((result.powers>=0)&(result.powers<=1))


def test_weighted_scan_constant_signal_rejected():
    with pytest.raises(ValueError):
        weighted_period_scan(np.arange(12.),np.ones(12),np.ones(12),np.linspace(2,8,50))


def test_weighted_scan_input_shape_rejected():
    with pytest.raises(ValueError):
        weighted_period_scan(np.arange(12.),np.ones(11),np.ones(12),np.linspace(2,8,50))


def test_leave_one_group_out_preserves_strong_period():
    t,y,e,_,groups=fixture()
    out=leave_one_group_out_periodogram(t,y,e,groups,np.linspace(10,17,350))
    assert len(out.omitted)==3
    assert all(shift<0.02 for shift in out.relative_period_shifts.values())


def test_leave_one_group_out_rejects_single_group():
    t,y,e,_,_=fixture()
    with pytest.raises(ValueError):
        leave_one_group_out_periodogram(t,y,e,['all']*len(t),np.linspace(10,17,50))


def test_activity_regression_known_slope():
    t,_,e,x,g=fixture()
    rng=np.random.default_rng(71)
    rv=1.7*x+rng.normal(0,e)
    result=leave_one_group_out_activity(rv,e,x,g)
    assert abs(result.full_slope-1.7)<0.09
    assert result.sign_stable
    assert len(result.omitted_slopes)==3


def test_activity_slope_changes_when_group_is_different():
    t,_,e,x,g=fixture()
    y=np.where(g=='late',-1.2*x,2.0*x)
    result=leave_one_group_out_activity(y,e,x,g)
    assert result.max_absolute_slope_shift>0.25


def test_activity_rejects_constant_proxy():
    t,_,e,_,g=fixture()
    with pytest.raises(ValueError):
        leave_one_group_out_activity(np.ones(len(t)),e,np.ones(len(t)),g)
