"""Structural variants of one UML-specified Aedes life cycle (daily time step).

Vital rates: Tran et al. (2013), Tables 2-3 (Ae. albopictus). All variants share
stages, parameters and forcing; they differ only in choices that the UML
specification names but does not resolve:

  form   how larval density enters daily survival
         'compensatory'     s = s0 / (1 + x)            (Beverton-Holt type)
         'exponential'      s = s0 * exp(-mu_L * x)     (hazard linear in density)
         'overcompensatory' s = s0 / (1 + x**b)         (Maynard Smith-Slatkin type)
         with x = L / K
  order  position of larval processes in the day
         'diagram'      hatch -> read density -> moult/pupate -> die (activity diagram)
         'synchronous'  read density at start of day -> die -> moult/pupate -> hatch
         'mortality'    hatch -> read density -> die -> moult/pupate
  k      larval sub-stages: 1 (one compartment) or 4 (the instars of the state machine)
  ctrl   'end'   larvicide after the day's population processes (activity diagram)
         'start' larvicide before larval density is read
"""
import itertools
import numpy as np

FORMS = ("compensatory", "exponential", "overcompensatory")
ORDERS = ("diagram", "synchronous", "mortality")
KS = (1, 4)
CTRLS = ("end", "start")

PAR = dict(beta1=95., beta2=75., sigma=.5, muE=.05, muL=.08, muP=.03, muem=.1,
           muA=.02, mur=.08, TE=10.4, TDDE=110., gAem=.4, gAh=.2, gAo=.2,
           TAg=10., TDDAg=77., K=250000., b=3.,
           muED=.01)                  # diapausing eggs: assumption of this study

# Diapause rule of the UML diagrams, after Loncaric and Hackenberger (2013): eggs are
# dormant when photoperiod OR temperature is below its threshold
LATITUDE, PHP_MIN, T_MIN = 45., 12., 8.          # degrees N, hours, deg C


def photoperiod(d, lat=LATITUDE):
    """Day length (h) from solar declination; d = 0 is 1 January."""
    decl = np.radians(23.45) * np.sin(2 * np.pi * (284 + d % 365 + 1) / 365)
    return 24 / np.pi * np.arccos(np.clip(-np.tan(np.radians(lat)) * np.tan(decl), -1, 1))


def diapause(d, T, php_min=PHP_MIN, t_min=T_MIN, lat=LATITUDE):
    return photoperiod(d, lat) < php_min or T < t_min


def seasonal_T(d, mean=15.5, amp=8.5):
    """Idealised temperate daily mean temperature, maximum around 1 August."""
    return mean + amp * np.cos(2 * np.pi * ((d % 365) - 213) / 365)


def rates(T, p):
    """Daily rates; parameters may be scalars or arrays (one entry per run)."""
    return dict(
        fE=np.clip((T - p["TE"]) / p["TDDE"], 0, 1),
        fL=max(0., -.0007 * T * T + .0392 * T - .3911),
        fP=min(1., max(0., .0008 * T * T - .0051 * T + .0319)),
        fAg=np.clip((T - p["TAg"]) / p["TDDAg"], 0, 1),
        mL=np.exp(-T / 2) + p["muL"], mP=np.exp(-T / 2) + p["muP"],
        mA=np.maximum(p["muA"], .04417 + .00217 * T))


def larval_survival(L, r, p, form, dt=1.):
    x, s0 = L / p["K"], np.exp(-r["mL"] * dt)
    if form == "compensatory":
        return s0 / (1 + x) ** dt
    if form == "exponential":
        return s0 * np.exp(-p["muL"] * x * dt)
    return s0 / (1 + x ** p["b"]) ** dt


def simulate(years=30, form="exponential", order="diagram", k=1, ctrl="end",
             T=None, par=None, larv=0., adult=0., every=14, win=(152, 273),
             K_scale=1., control_from=0, amp=8.5, mean=15.5, sub=1,
             php_min=PHP_MIN, t_min=T_MIN, dates=None):
    """Daily series for one structural variant and a batch of B runs.

    par values, larv, adult and K_scale may be scalars or length-B arrays.
    T=None: seasonal forcing with diapause, controls inside win (days of year);
    T=number: constant temperature, no diapause, controls all year.
    larv, adult: proportion killed at each treatment.
    sub: number of equal sub-steps per day (1 = daily model).
    dates: (first, last + 1) day of hatching instead of the diapause rule (comparison only).
    Returns arrays of shape (days, B)."""
    p = {a: np.asarray(v, float) for a, v in dict(PAR, **(par or {})).items()}
    p["K"] = p["K"] * K_scale
    larv, adult = np.asarray(larv, float), np.asarray(adult, float)
    B = np.broadcast(*p.values(), larv, adult).size
    n = int(years * 365)
    E, P, L = np.full(B, 1e6), np.zeros(B), np.zeros((k, B))
    a = np.zeros((7, B))              # em, 1h, 1g, 1o, 2h, 2g, 2o
    out = np.zeros((4, n, B))
    cache = {}
    dt = 1. / sub
    g, gh, go = p["gAem"] * dt, p["gAh"] * dt, p["gAo"] * dt
    for t in range(n):
        d = t % 365
        key = d if T is None else 0
        if key not in cache:
            r = rates(seasonal_T(d, mean, amp) if T is None else T, p)
            r["sa"], r["sr"] = np.exp(-r["mA"] * dt), np.exp(-(r["mA"] + p["mur"]) * dt)
            r["sP"], r["em"] = np.exp(-r["mP"] * dt), p["sigma"] * np.exp(-p["muem"])
            cache[key] = r
        r = cache[key]
        if T is not None:
            active = True
        elif dates:
            active = dates[0] <= d < dates[1]
        else:
            active = not diapause(d, seasonal_T(d, mean, amp), php_min, t_min)
        treat = t >= control_from * 365 and (
            (win[0] <= d < win[1] and (d - win[0]) % every == 0)
            if T is None else t % every == 0)
        if treat and ctrl == "start":
            L = L * (1 - larv)
        for _ in range(sub):
            # eggs: hatch, then die; no hatching and lower mortality in diapause
            h = E * r["fE"] * dt if active else np.zeros(B)
            E = (E - h) * np.exp(-(p["muE"] if active else p["muED"]) * dt)
            # larvae
            q = min(1., k * r["fL"] * dt)      # mean duration 1/fL for every k
            if order != "synchronous":
                L = L.copy()
                L[0] += h
            s = larval_survival(L.sum(0), r, p, form, dt)
            if order != "diagram":
                L = L * s
            moult = L * q
            L = L - moult
            L[1:] += moult[:-1]
            if order == "diagram":
                L = L * s
            if order == "synchronous":
                L[0] += h
            # pupae
            em = P * r["fP"] * dt
            P = (P - em) * r["sP"] + moult[-1]
            # adult females
            sa, sr, gg = r["sa"], r["sr"], r["fAg"] * dt
            E = E + go * (p["beta1"] * a[3] + p["beta2"] * a[6])
            a = np.stack([
                a[0] * (1 - g) * sa + r["em"] * em,
                a[1] * (1 - gh) * sr + g * a[0] * sa,
                a[2] * (1 - gg) * sa + gh * a[1] * sr,
                a[3] * (1 - go) * sr + gg * a[2] * sa,
                a[4] * (1 - gh) * sr + go * (a[3] + a[6]) * sr,
                a[5] * (1 - gg) * sa + gh * a[4] * sr,
                a[6] * (1 - go) * sr + gg * a[5] * sa])
        if treat:
            if ctrl == "end":
                L = L * (1 - larv)
            a = a * (1 - adult)
        out[0, t], out[1, t], out[2, t], out[3, t] = E, L.sum(0), P, a.sum(0)
    return dict(zip("ELPA", out))


def variants(control=False):
    base = itertools.product(FORMS, ORDERS, KS, CTRLS if control else ("end",))
    return [dict(form=f, order=o, k=k, ctrl=c) for f, o, k, c in base]


def annual_growth(order, k, par, sub=1):
    """Low-density annual multiplication factor of eggs (independent of form)."""
    q = dict(PAR, **par)
    q["K"] = 1e60
    e = simulate(years=6, order=order, k=k, par=q, sub=sub)["E"]
    return e[-1] / e[-366]


def recalibrated_muL(order, k, par=None, ref=("diagram", 4), sub=1):
    """Larval mortality that gives (order, k) the low-density annual growth
    of the reference variant (the literal reading of the UML diagrams)."""
    par = dict(par or {})
    target = np.log(annual_growth(*ref, par))[0]
    grid = np.linspace(.005, .30, 119)
    g = np.log(annual_growth(order, k, dict(par, muL=grid), sub))
    assert g.min() < target < g.max()
    return float(np.interp(-target, -g, grid))
