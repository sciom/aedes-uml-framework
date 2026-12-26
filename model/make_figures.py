"""Draw Fig. 6 of the manuscript from results/*.csv (vector PDF and 300-dpi PNG)."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from aedes_variants import FORMS, ORDERS, KS

H = os.path.dirname(os.path.abspath(__file__))
COL = dict(zip(FORMS, ("#257de0", "#f47230", "#00b894")))
MARK = dict(diagram="o", synchronous="s", mortality="^")
ONAME = dict(diagram="diagram order", synchronous="synchronous", mortality="mortality first")
INK, SOFT = "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": SOFT, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": SOFT, "ytick.color": SOFT, "axes.titlesize": 8.5, "axes.titleweight": "bold",
    "axes.titlelocation": "left", "legend.frameon": False, "axes.grid": True,
    "grid.color": "#e6e6e6", "grid.linewidth": .6, "axes.axisbelow": True, "pdf.fonttype": 42})


def load(n):
    return list(csv.DictReader(open(os.path.join(H, "results", n + ".csv"))))


def key(r):
    return r["form"], r["order"], int(r["k"])


main = {key(r): float(r["long_term"]) for r in load("main") if r["calibration"] == "shared"
        and r["control"] == "larvicide" and float(r["level"]) == .5 and r["ctrl"] == "end"}
step = {}
for r in load("step"):
    step.setdefault(key(r), []).append((int(r["substeps"]), float(r["first_season"])))

FIG = os.path.join(H, "..", "figures")
os.makedirs(FIG, exist_ok=True)

f, (a, b) = plt.subplots(1, 2, figsize=(7.4, 4), gridspec_kw=dict(wspace=.25, width_ratios=[1.2, 1]))
y, ticks = 0, []
for k in KS:
    a.text(100, y + .75, "one larval compartment" if k == 1 else "four instars", ha="right", fontsize=7.5, color=SOFT)
    for m in FORMS:
        for o in ORDERS:
            v = main[m, o, k]
            a.plot([30, v], [y, y], color="#cfcfcf", lw=1.2, zorder=1)
            a.plot(v, y, MARK[o], color=COL[m], ms=6.5, zorder=3, mec="white", mew=.6)
            ticks.append((y, ONAME[o]))
            y -= 1
    y -= 1.2
a.axvline(30, color=INK, lw=1.3, zorder=2)
a.text(30, 1.75, "removing 30 % of habitat", fontsize=7, va="center", ha="center")
a.set(xlim=(0, 100), ylim=(-19, 1.3), xlabel="Long-term reduction in adult females (%)")
a.set_title("(a) Larviciding compared with habitat removal", pad=16)
a.set_yticks([t[0] for t in ticks], [t[1] for t in ticks], fontsize=7)
a.grid(axis="y", visible=False)
for (m, o, k), z in step.items():
    z.sort()
    b.plot([q[0] for q in z], [q[1] for q in z], color=COL[m], marker=MARK[o], ms=4, lw=1.4,
           ls="-" if k == 4 else (0, (3, 1.5)))
b.set_xscale("log", base=2)
b.set_xticks([1, 2, 4, 8, 16], ["1", "2", "4", "8", "16"])
b.set(xlabel="Steps per day", ylabel="First-season reduction (%)", ylim=(0, 65))
b.set_title("(b) Effect of a finer time step", pad=16)
h = ([plt.Line2D([], [], color=COL[m], lw=2, label=m) for m in FORMS]
     + [plt.Line2D([], [], color=SOFT, ls="", marker=MARK[o], ms=5, label=ONAME[o]) for o in ORDERS]
     + [plt.Line2D([], [], color=SOFT, lw=1.4, ls=l, label=n) for l, n in (((0, (3, 1.5)), "one compartment"), ("-", "four instars"))])
f.legend(handles=h, loc="lower center", ncol=4, bbox_to_anchor=(.5, -.14), fontsize=7.5)
for e in ("pdf", "png"):
    f.savefig(os.path.join(FIG, "ImplementationVariants." + e), dpi=300, bbox_inches="tight")
