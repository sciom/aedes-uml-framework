"""Checks of the model code: python3 test_model.py (a few seconds)."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from multiprocessing import Pool
import numpy as np
from aedes_variants import diapause, photoperiod, PAR, larval_survival, rates, seasonal_T, simulate, variants, recalibrated_muL, annual_growth

def scaling(v):
    """Rescaling K rescales the attractor exactly (Section 3.1)."""
    A = simulate(years=16, K_scale=np.array([1, .7, 3.]), larv=np.array([.25] * 3), **v)["A"][-365:]
    # a declining population is not on an attractor, so only persistent ones are tested
    return A[-1, 0] < 1 or np.allclose(A[:, 1:] / A[:, :1], [[.7, 3.]], rtol=5e-3)

def main():
    # survival equals s0 at zero density, declines with density, lies in (0, 1]
    p = {a: np.asarray(x) for a, x in PAR.items()}
    r = rates(25., p)
    for f in ("compensatory", "exponential", "overcompensatory"):
        s = larval_survival(np.linspace(0, 5e6, 50), r, p, f)
        assert np.isclose(s[0], np.exp(-r["mL"])) and (np.diff(s) < 0).all() and (s > 0).all()
    # forcing range and Table 3 of Tran et al. (2013) at 25 C, by hand
    T = seasonal_T(np.arange(365)); assert abs(T.max() - 24) < .01 and abs(T.min() - 7) < .01
    assert np.isclose(r["fL"], -.4375 + .98 - .3911) and np.isclose(r["fP"], .5 - .1275 + .0319)
    # diapause rule: dormant from autumn to spring equinox; each threshold acts on its own
    act = [d for d in range(365) if not diapause(d, seasonal_T(d))]
    assert act == list(range(act[0], act[-1] + 1)) and abs(act[0] - 80) <= 1 and abs(act[-1] - 263) <= 1
    assert abs(photoperiod(171) - 15.4) < .2 and diapause(171, 7.9) and not diapause(171, 8.) and diapause(0, 20.)
    # no control = zero-dose control
    v = variants()[0]
    assert np.array_equal(simulate(years=2, **v)["A"], simulate(years=2, larv=0., control_from=1, **v)["A"])
    # recalibration equalises annual low-density growth
    g0 = annual_growth("diagram", 4, {})[0]
    for o, k in (("synchronous", 1), ("mortality", 4)):
        assert abs(annual_growth(o, k, {"muL": recalibrated_muL(o, k)})[0] / g0 - 1) < .01
    with Pool(8) as q:
        assert all(q.map(scaling, variants()))
    print("all checks passed")

if __name__ == "__main__":
    main()
