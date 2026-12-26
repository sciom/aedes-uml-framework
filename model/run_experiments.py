"""Run all simulation experiments of the manuscript; writes results/*.csv and
results/summary.json. A few minutes on 16 cores."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import csv, itertools, json, sys
from multiprocessing import Pool
import numpy as np
from aedes_variants import (PAR, FORMS, ORDERS, KS, simulate, variants,
                            recalibrated_muL, annual_growth)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
Y = 26                                   # years; last 3 = long-term response
DOSES = np.round(np.arange(0, 1, .05), 2)
KEYS = ("form", "order", "k", "ctrl")


def reduction(v, par=None, long=True, years=Y, **ctl):
    """Percent reduction of annual mean adult females; first column = control."""
    if long:
        A = simulate(years=years, par=par, **ctl, **v)["A"][-3 * 365:]
    else:                                 # first treated season after spin-up
        A = simulate(years=16, par=par, control_from=15, **ctl, **v)["A"][-365:]
    return A.mean(0)


def lhs(n, names, spread, seed):
    rng = np.random.default_rng(seed)
    u = np.stack([(rng.permutation(n) + rng.random(n)) / n for _ in names])
    return {a: PAR[a] * (1 + spread * (2 * x - 1)) for a, x in zip(names, u)}


UNC = ("beta1", "beta2", "sigma", "muE", "muL", "muP", "muem", "mur", "TE",
       "TDDE", "gAem", "gAh", "gAo", "TAg", "TDDAg", "muED")


def job(a):
    kind, v, x = a
    if kind == "main":
        rows = []
        mu = recalibrated_muL(v["order"], v["k"])
        n = len(DOSES)
        larv = np.r_[DOSES, np.zeros(3)]
        adu = np.r_[np.zeros(n), .25, .5, 0]
        K = np.r_[np.ones(n + 2), .7]
        for cal, par in (("shared", {}), ("recalibrated", {"muL": mu})):
            L = reduction(v, par, larv=larv, adult=adu, K_scale=K)
            F = reduction(v, par, False, larv=larv, adult=adu)
            for i in range(n + 3):
                what = ("larvicide", larv[i]) if i < n else (
                    ("adulticide", adu[i]) if i < n + 2 else ("source_reduction", .3))
                rows.append(dict(v, calibration=cal, muL=par.get("muL", PAR["muL"]),
                    control=what[0], level=what[1],
                    long_term=100 * (1 - L[i] / L[0]),
                    first_season=100 * (1 - F[i] / F[0]) if what[0] != "source_reduction" else ""))
        return rows
    if kind == "growth":
        return [dict(v, growth=annual_growth(v["order"], v["k"], {})[0],
                     muL_recalibrated=recalibrated_muL(v["order"], v["k"]))]
    if kind == "season":
        mu = recalibrated_muL(v["order"], v["k"])
        rows = []
        for cal, par in (("shared", {}), ("recalibrated", {"muL": mu})):
            s = simulate(years=16, par=par, **v)["A"].reshape(16, 365)
            c = simulate(years=8, T=25., par=par, **v)["A"][-1000:, 0]
            rows += [dict(v, calibration=cal, day=d + 1, adults=s[-1, d],
                          relative=s[-1, d] / s[-1].mean(),
                          cv_constant=c.std() / c.mean(),
                          between_year=abs(s[-1].mean() / s[-2].mean() - 1))
                     for d in range(365)]
        return rows
    if kind == "step":
        A = reduction(v, years=18, larv=np.array([0, .5]), sub=x)
        F = reduction(v, None, False, larv=np.array([0, .5]), sub=x)
        return [dict(v, substeps=x, long_term=100 * (1 - A[1] / A[0]),
                     first_season=100 * (1 - F[1] / F[0]))]
    if kind == "unc":
        n = 200
        p = lhs(n, UNC, .1, 1)
        p = {a: np.r_[b, b] for a, b in p.items()}
        lv = np.r_[np.zeros(n), np.full(n, .5)]
        A = reduction(v, p, larv=lv)
        F = reduction(v, p, False, larv=lv)
        return [dict(v, draw=i, baseline=A[i], long_term=100 * (1 - A[i + n] / A[i]),
                     first_season=100 * (1 - F[i + n] / F[i])) for i in range(n)]
    if kind == "b":
        bs = np.array([1, 1.5, 2, 3, 4, 5, 6.])
        n = len(bs)
        lv = np.repeat([0, .1, .25, .5], n)
        par = {"b": np.tile(bs, 4)}
        A = reduction(v, par, larv=lv).reshape(4, n)
        F = reduction(v, par, False, larv=lv).reshape(4, n)
        return [dict(v, b=bs[j], dose=[0, .1, .25, .5][i],
                     long_term=100 * (1 - A[i, j] / A[0, j]),
                     first_season=100 * (1 - F[i, j] / F[0, j]))
                for i in (1, 2, 3) for j in range(n)]
    if kind == "context":                 # climate and diapause-mortality settings
        rows = []
        for name, kw, par in (("reference", {}, {}), ("mean 14.5 C", dict(mean=14.5), {}),
                              ("mean 16.5 C", dict(mean=16.5), {}),
                              ("muED 0.005", {}, dict(muED=.005)),
                              ("muED 0.015", {}, dict(muED=.015)),
                              ("photoperiod 11.5 h", dict(php_min=11.5), {}),
                              ("photoperiod 12.5 h", dict(php_min=12.5), {}),
                              ("hatching dates of Tran et al.", dict(dates=(69, 273)), {})):
            A = reduction(v, par, larv=np.array([0, .5]), **kw)
            F = reduction(v, par, False, larv=np.array([0, .5]), **kw)
            rows.append(dict(v, setting=name, baseline=A[0],
                             long_term=100 * (1 - A[1] / A[0]),
                             first_season=100 * (1 - F[1] / F[0])))
        return rows


def write(name, rows):
    with open(os.path.join(OUT, name + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def anova(rows, y, factors=("form", "order", "k")):
    """Sum-of-squares shares for a balanced full factorial (one value per cell)."""
    val = np.array([r[y] for r in rows], float)
    lab = {f: np.array([r[f] for r in rows]) for f in factors}
    tot, eff, ss = ((val - val.mean()) ** 2).sum(), {(): np.full(len(val), val.mean())}, {}
    for m in range(1, len(factors) + 1):
        for c in itertools.combinations(factors, m):
            cell = np.array(["|".join(str(lab[f][i]) for f in c) for i in range(len(val))])
            means = np.array([val[cell == z].mean() for z in cell])
            eff[c] = means - sum(eff[s] for q in range(m) for s in itertools.combinations(c, q))
            ss[" x ".join(c)] = float((eff[c] ** 2).sum() / tot)
    return ss


def main():
    os.makedirs(OUT, exist_ok=True)
    V, VC = variants(), variants(True)
    over = [v for v in V if v["form"] == "overcompensatory"]
    jobs = ([("unc", v, None) for v in V] + [("step", v, m) for m in (16, 8, 4, 2, 1) for v in V]
            + [("main", v, None) for v in VC] + [("context", v, None) for v in V]
            + [("season", v, None) for v in V] + [("b", v, None) for v in over]
            + [("growth", v, None) for v in V if v["form"] == "exponential"])
    res = {}
    with Pool(min(16, os.cpu_count())) as p:
        for (kind, _, _), rows in zip(jobs, p.imap(job, jobs, chunksize=1)):
            res.setdefault(kind, []).extend(rows)
    for kind, rows in res.items():
        write(kind, rows)

    S = {}
    m = res["main"]
    pick = lambda cal, c, l, ctrl="end": [r for r in m if r["calibration"] == cal
            and r["control"] == c and r["level"] == l and r["ctrl"] == ctrl]
    for cal in ("shared", "recalibrated"):
        for c, l in (("larvicide", .25), ("larvicide", .5), ("larvicide", .8),
                     ("adulticide", .25), ("adulticide", .5), ("source_reduction", .3)):
            rows = pick(cal, c, l)
            for y in ("long_term", "first_season"):
                if rows[0][y] == "":
                    continue
                z = np.array([r[y] for r in rows])
                S[f"{cal}|{c}|{l}|{y}"] = dict(min=z.min(), median=float(np.median(z)), max=z.max(),
                    n_below_30=int((z < 30).sum()), anova=anova(rows, y) if np.ptp(z) > 1e-6 else None)
        d = [abs(a[y] - b[y]) for y in ("long_term", "first_season") for l in DOSES[1:]
             for a, b in zip(pick(cal, "larvicide", l), pick(cal, "larvicide", l, "start"))]
        S[f"{cal}|control_position_max_abs_difference"] = max(d)
        thr = []
        for v in V:
            z = [r for r in m if r["calibration"] == cal and r["control"] == "larvicide"
                 and all(r[q] == v[q] for q in KEYS)]
            thr.append(next((r["level"] for r in z if r["long_term"] > 99), None))
        S[f"{cal}|dose_for_99pct_long_term"] = [dict(v, dose=t) for v, t in zip(V, thr)]
    for y in ("long_term", "first_season"):
        z = np.array([r[y] for r in res["unc"]]).reshape(len(V), -1)
        assert np.isfinite(z).all()
        S[f"uncertainty|{y}"] = dict(
            structural_share=z.mean(1).var() / z.var(),
            parametric_share=z.var(1).mean() / z.var(),
            within_sd=[float(q) for q in z.std(1)], sd_of_variant_means=z.mean(1).std(),
            range_of_variant_means=[z.mean(1).min(), z.mean(1).max()],
            within_90=[[float(q) for q in np.percentile(a, [5, 95])] for a in z])
        for x in (1, 2, 4, 8, 16):
            rows = [r for r in res["step"] if r["substeps"] == x]
            q = np.array([r[y] for r in rows])
            by = [np.ptp([r[y] for r in rows if (r["form"], r["k"]) == c])
                  for c in itertools.product(FORMS, KS)]
            S[f"step|{x}|{y}"] = dict(min=q.min(), max=q.max(), max_order_range=max(by))
        for n in dict.fromkeys(r["setting"] for r in res["context"]):
            q = [r[y] for r in res["context"] if r["setting"] == n]
            S[f"context|{n}|{y}"] = [min(q), max(q)]
        S[f"b_scan_min|{y}"] = min((r[y], r["b"], r["order"], r["k"], r["dose"]) for r in res["b"])
    S["max_cv_constant"] = max(r["cv_constant"] for r in res["season"])
    S["max_between_year"] = max(r["between_year"] for r in res["season"])
    S["peak_day"] = {cal: sorted({max((r["relative"], r["day"]) for r in res["season"] if r["calibration"] == cal
        and all(r[q] == v[q] for q in KEYS))[1] for v in V}) for cal in ("shared", "recalibrated")}
    S["growth"] = res["growth"]
    json.dump(S, open(os.path.join(OUT, "summary.json"), "w"), indent=1,
              default=lambda o: o.item() if hasattr(o, "item") else str(o))


if __name__ == "__main__":
    main()
