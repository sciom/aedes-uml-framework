"""Build supplementary/S6_numerical_experiment.pdf and S6_model_code.zip from results/ (needs pdflatex)."""
import csv, glob, json, os, shutil, subprocess, tempfile, zipfile
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, "..", "supplementary")
load = lambda n: list(csv.DictReader(open(os.path.join(H, "results", n + ".csv"))))
J = json.load(open(os.path.join(H, "results", "summary.json")))
f1 = lambda x: "%.1f" % float(x)
ON = dict(diagram="diagram", synchronous="synchronous", mortality="mortality first")
key = lambda r: (r["form"], r["order"], r["k"])
main = [r for r in load("main") if r["ctrl"] == "end"]
def val(cal, ctl, lev, y):
    return {key(r): f1(r[y]) for r in main if (r["calibration"], r["control"]) == (cal, ctl) and float(r["level"]) == lev}
cols = [val(c, "larvicide", .5, y) for c in ("shared", "recalibrated") for y in ("first_season", "long_term")]
cols += [val("shared", "adulticide", .25, y) for y in ("first_season", "long_term")]
fine = {key(r): f1(r["first_season"]) for r in load("step") if r["substeps"] == "16"}
finel = {key(r): f1(r["long_term"]) for r in load("step") if r["substeps"] == "16"}
os.makedirs(OUT, exist_ok=True)
T1 = "\n".join(" & ".join([k[0], ON[k[1]], k[2]] + [c[k] for c in cols] + [fine[k], finel[k]]) + r" \\" for k in cols[0])
rng = lambda v: "%.1f--%.1f" % tuple(v)
NAME = {"reference": "Reference", "mean 14.5 C": r"Mean temperature 1 $^\circ$C lower", "mean 16.5 C": r"Mean temperature 1 $^\circ$C higher",
        "muED 0.005": r"Dormant egg mortality 0.005 day$^{-1}$", "muED 0.015": r"Dormant egg mortality 0.015 day$^{-1}$",
        "photoperiod 11.5 h": "Photoperiod threshold 11.5 h", "photoperiod 12.5 h": "Photoperiod threshold 12.5 h",
        "hatching dates of Tran et al.": "Hatching 10 March--30 September, as in Tran et al. (2013)"}
T2 = "\n".join("%s & %s & %s \\\\" % (t, rng(J["context|%s|first_season" % n]), rng(J["context|%s|long_term" % n])) for n, t in NAME.items())
T3 = "\n".join("%d & %s & %.1f & %s & %.1f \\\\" % (x, rng([J[f"step|{x}|first_season"][q] for q in ("min", "max")]), J[f"step|{x}|first_season"]["max_order_range"],
     rng([J[f"step|{x}|long_term"][q] for q in ("min", "max")]), J[f"step|{x}|long_term"]["max_order_range"]) for x in (1, 2, 4, 8, 16))
g = [r["growth"] for r in J["growth"]]; mu = [r["muL_recalibrated"] for r in J["growth"]]
u = {y: 100 * J["uncertainty|" + y]["structural_share"] for y in ("first_season", "long_term")}
TEX = r"""\documentclass[10pt]{article}
\usepackage[a4paper,margin=2.2cm]{geometry}\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}\usepackage{amsmath,booktabs}
\setlength{\parindent}{0pt}\setlength{\parskip}{.6em}
\begin{document}
\section*{Supplementary Material S6: Numerical experiment with 18 implementations}
This file describes the model of Section 7 and reports the results for every variant. The code, tests and result files are in \texttt{S6\_model\_code.zip}.

\subsection*{1. Model}
State variables: eggs; larvae in $k$ sub-stages; pupae; emerging females; and host-seeking, resting and ovipositing females, the last three separately for females that have and have not yet laid eggs. The time step is one day. Transition rates are applied as daily probabilities and mortality rates $m$ as daily survival $\exp(-m)$. A larva leaves its sub-stage with daily probability $\min(1, k f_L)$, so the mean duration is $1/f_L$ for both values of $k$. Forms of density dependence are given in Eq.~\eqref{s}, with $x=L/K$ and $b=3$:
\begin{equation}
s(x)=e^{-m_L}g(x),\qquad g(x)=(1+x)^{-1},\quad e^{-\mu_L x},\quad\text{or}\quad (1+x^b)^{-1}.\label{s}
\end{equation}
Order of larval processes. \textit{Diagram}: hatch, read density, moult or pupate, die. \textit{Synchronous}: read density, die, moult, add hatched larvae. \textit{Mortality first}: hatch, read density, die, moult. Control is applied at the end of the day, as in the activity diagram.

\textbf{Climate and diapause.} Mean daily temperature is $T(d)=15.5+8.5\cos(2\pi(d-213)/365)$ $^\circ$C with $d=0$ on 1 January. Day length follows from solar declination $\delta=23.45^\circ\sin(2\pi(285+d)/365)$ at latitude $\varphi=45^\circ$N as $\frac{24}{\pi}\arccos(-\tan\varphi\tan\delta)$. Eggs are dormant, that is, they do not hatch and die at the lower rate, when day length is below 12 h or temperature is below 8 $^\circ$C. Diapause affects eggs only.

\textbf{Simplifications relative to Tran et al. (2013).} Density-dependent emergence of pupae is omitted, $K$ is constant, and hatching does not require rain.

\begin{center}\small Table S6.1. Parameters, from Tran et al. (2013) except where noted. Negative rates are set to zero.\\[3pt]
\begin{tabular}{ll}\toprule
Eggs per female, first and later ovipositions & 95; 75 \\
Sex ratio at emergence & 0.5 \\
Egg mortality; dormant eggs (assumption of this study) & 0.05; 0.01 day$^{-1}$ \\
Egg development rate & $(T-10.4)/110$ day$^{-1}$ \\
Larval development rate $f_L$ & $-0.0007T^2+0.0392T-0.3911$ day$^{-1}$ \\
Larval mortality $m_L$ & $\exp(-T/2)+\mu_L$, $\mu_L=0.08$ day$^{-1}$ \\
Pupal development rate & $0.0008T^2-0.0051T+0.0319$ day$^{-1}$ \\
Pupal mortality; mortality at emergence & $\exp(-T/2)+0.03$ day$^{-1}$; 0.1 \\
Emerging female development rate & 0.4 day$^{-1}$ \\
Host finding; oviposition rate & 0.2; 0.2 day$^{-1}$ \\
Egg maturation rate & $(T-10)/77$ day$^{-1}$ \\
Adult mortality & $\max(0.02,\ 0.04417+0.00217T)$ day$^{-1}$ \\
Added mortality when seeking hosts or sites & 0.08 day$^{-1}$ \\
Capacity parameter $K$ & 250,000 larvae ha$^{-1}$ \\\bottomrule
\end{tabular}\end{center}

\subsection*{2. Experiments}
Treatments every 14 days from 1 June to 30 September killed a fixed proportion of larvae or of adult females; source reduction lowered $K$ by 30\% permanently. The first-season response refers to the first treated year after 15 years without control, the long-term response to the last three of 26 treated years (18 years in the time-step experiment). \textit{Shared rates}: identical parameters. \textit{Equal growth}: $\mu_L$ recalibrated so that annual multiplication at low density equals that of the variant with diagram order and $k=4$. With shared rates this factor ranged from @G0@ to @G1@; the recalibrated $\mu_L$ ranged from @M0@ to @M1@ day$^{-1}$. In the uncertainty analysis, 16 parameters were varied together by $\pm$10\% in 200 Latin hypercube samples, the same in all variants. The model is deterministic, so shares of variation are descriptive.

\clearpage
\subsection*{3. Results}
\begin{center}\small Table S6.2. Reduction in the annual mean number of adult females (\%). FS, first season; LT, long term.\\[3pt]
\setlength{\tabcolsep}{4pt}\begin{tabular}{llrrrrrrrrr}\toprule
&&& \multicolumn{4}{c}{Larvicide 50\%} & \multicolumn{2}{c}{Adulticide 25\%} & \multicolumn{2}{c}{Larvicide 50\%,}\\
&&& \multicolumn{2}{c}{shared rates} & \multicolumn{2}{c}{equal growth} & \multicolumn{2}{c}{shared rates} & \multicolumn{2}{c}{16 steps per day}\\
Form & Order & $k$ & FS & LT & FS & LT & FS & LT & FS & LT\\\midrule
@T1@
\bottomrule\end{tabular}\end{center}
Source reduction by 30\% gave a long-term reduction of 30.0\% in every variant.

\begin{center}\small Table S6.3. Range among the 18 variants for larvicide 50\% (\%) in other settings, shared rates.\\[3pt]
\begin{tabular}{lrr}\toprule Setting & First season & Long term\\\midrule
@T2@
\bottomrule\end{tabular}

\bigskip Table S6.4. Effect of the time step for larvicide 50\%, shared rates. Order effect: largest difference among process orders for the same form and $k$ (percentage points).\\[3pt]
\begin{tabular}{rrrrr}\toprule Steps per day & First season & Order effect & Long term & Order effect\\\midrule
@T3@
\bottomrule\end{tabular}\end{center}
In the uncertainty analysis, differences between variants accounted for @U0@\% of the variance in the first-season response and @U1@\% in the long-term response. Applying larvicide at the start instead of the end of the day changed the reduction by at most @C@ percentage points at any dose. Long-term reductions close to 100\% indicate decline towards extinction in a closed model and should not be read as field predictions.

\subsection*{Reference}
Tran, A., et al., 2013. A rainfall- and temperature-driven abundance model for \textit{Aedes albopictus} populations. Int. J. Environ. Res. Public Health 10, 1698--1719. doi:10.3390/ijerph10051698
\end{document}
"""
for a, b in dict(G0="%.1f" % min(g), G1="%.1f" % max(g), M0="%.3f" % min(mu), M1="%.3f" % max(mu), T1=T1, T2=T2, T3=T3,
                 U0="%.0f" % u["first_season"], U1="%.0f" % u["long_term"], C="%.1f" % J["shared|control_position_max_abs_difference"]).items():
    TEX = TEX.replace("@%s@" % a, b)
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "s.tex"), "w").write(TEX)
    for _ in range(2):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "s.tex"], cwd=d, check=True, stdout=subprocess.DEVNULL)
    shutil.copy(os.path.join(d, "s.pdf"), os.path.join(OUT, "S6_numerical_experiment.pdf"))
with zipfile.ZipFile(os.path.join(OUT, "S6_model_code.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(glob.glob(os.path.join(H, "*.py")) + glob.glob(os.path.join(H, "results", "*"))):
        z.write(p, os.path.relpath(p, H))
