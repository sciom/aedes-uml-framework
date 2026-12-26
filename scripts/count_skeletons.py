"""Count how many class-diagram elements have a named counterpart in the generated skeletons (Table 6).
python3 scripts/count_skeletons.py
Python: a class with the same name; attributes and operations by snake_case name inside that class.
R and NetLogo have no classes, so the counterpart of each element is listed in MAP below; an entry counts
only if the identifier occurs in the generated code outside comments. Writes skeleton_counts.csv."""
import ast, csv, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; G = ROOT / "code_generators"; H = Path(__file__).resolve().parent
py = subprocess.run([sys.executable, "-I", G / "generate_python_ode.py"], capture_output=True, text=True, check=True).stdout
r = subprocess.run(["Rscript", G / "generate_r_matrix.R"], capture_output=True, text=True, check=True).stdout
nl = (G / "generate_netlogo.nls").read_text()
r = re.sub(r"#.*", "", r); nl = re.sub(r";.*", "", nl)
MAP = """Egg|"E"|eggs
Larva|"L"|larvae
Pupa|"P"|pupae
Adult|"Af"|adults
Sex|"Am"|sex
SiteType||site-type
Simulation|simulate_aedes|go
Environment||update-environment
Temperature|temperature|
Precipitation|precipitation|
BreedingSite||is-breeding-site?
LifeStage.abundance|n0|total-eggs
LifeStage.developmentRate|d_E|param-dev-egg
LifeStage.mortalityRate|s_E|param-surv-egg
LifeStage.baseTemp|T_min|param-T-min
AquaticStage.carryingCapacity|K|param-K
AquaticStage.densityDependenceFactor|dd_alpha|
Egg.hatchingThreshold||hatching-threshold
Egg.diapauseState|diapause|in-diapause?
Egg.diapausePhotoperiodThreshold|L_diapause|param-diapause-L
Egg.diapauseTempThreshold|T_diapause|param-diapause-T
Egg.accumulatedDegreeDays||degree-days-accum
Egg.coldTolerance||cold-tolerance
Larva.instarNumber||instar
Larva.instarThresholds||instar-thresholds
Larva.accumulatedDegreeDays||degree-days-accum
Pupa.emergenceThreshold||emergence-threshold
Pupa.accumulatedDegreeDays||degree-days-accum
Adult.sex|"Am"|sex
Adult.age||age-days
Adult.gonotrophicCycleDay||gonotrophic-day
Adult.gonotrophicCycleLength|gonotrophic|gonotrophic-length
Adult.bloodfedStatus||bloodfed?
Adult.matedStatus||mated?
Adult.fecundity|fecundity|fecundity
Adult.flightRange||flight-range
Simulation.currentDay|day_index|ticks
Environment.currentDate|doy|current-doy
Environment.latitude|latitude|param-latitude
Temperature.dailyMean|T_mean|temp-mean
Temperature.dailyMin||temp-min
Temperature.dailyMax||temp-max
Precipitation.dailyAmount||precipitation
BreedingSite.siteType||site-type
BreedingSite.waterVolume||water-volume
BreedingSite.maxCapacity|K|param-K
LifeStage.processDailyDynamics()|build_matrix|eggs-step
LifeStage.getAbundance()||update-counts
AquaticStage.calculateDensityMortality()|density_survival|density-survival
Egg.hatch()||hatch-to-larva
Larva.pupate()||larva-pupate
Pupa.emerge()||pupa-emerge
Adult.mate()||adult-mate
Adult.seekHost()||adult-seek-host
Adult.developEggs()||adult-develop-eggs
Adult.oviposit()||adult-oviposit
Simulation.runDay()||go
Simulation.recordState()||update-counts
Environment.advanceDay()||update-environment
Environment.getPhotoperiod()|photoperiod|calculate-photoperiod
Temperature.update()|temperature|
Temperature.getDevelopmentModifier()|briere_rate|
Temperature.getMortalityModifier()|survival_modifier|survival-modifier
Precipitation.update()|precipitation|
BreedingSite.getLarvalDensity()||update-patch-densities"""
MAP = {a: (b, c) for a, b, c in (l.split("|") for l in MAP.splitlines())}
uml = (ROOT / "plantuml" / "AedesClassDiagram.puml").read_text()
classes = {n: b for n, b in re.findall(r"^(?:abstract )?(?:class|enum) (\w+) \{\n(.*?)^\}", uml, re.S | re.M)}
snake = lambda x: re.sub(r"(?<!^)(?=[A-Z])", "_", x).lower()
pc = {c.name: c for c in ast.parse(py).body if isinstance(c, ast.ClassDef)}
def python(cls, name=None, op=False):
    c = pc.get({"Simulation": "AedesODEModel"}.get(cls, cls))
    if c is None: return ""
    if name is None: return c.name
    s = snake(name)
    if op: return s if any(isinstance(f, ast.FunctionDef) and f.name == s for f in c.body) else ""
    names = {x.attr for x in ast.walk(c) if isinstance(x, ast.Attribute)} | {x.target.id for x in c.body if isinstance(x, ast.AnnAssign)}
    return s if s in names else ""
def other(key, k, code):
    i = MAP.get(key, ("", ""))[k]
    if i and not re.search(r"(?<![\w.-])" + re.escape(i) + r"(?![\w-])", code): sys.exit(f"{key}: '{i}' not found in generated code")
    return i
rows = []
for c, b in classes.items():
    items = [(c, "class", python(c))]
    items += [(f"{c}.{a}", "attribute", python(c, a)) for a in re.findall(r"^\s*- (\w+):", b, re.M)]
    items += [(f"{c}.{o}()", "operation", python(c, o, True)) for o in re.findall(r"^\s*\+ (\w+)\(", b, re.M)]
    rows += [(k, t, p, other(k, 0, r), other(k, 1, nl)) for k, t, p in items]
unused = set(MAP) - {x[0] for x in rows}
if unused: sys.exit(f"not in class diagram: {unused}")
with open(H / "skeleton_counts.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["element", "type", "python", "r", "netlogo"]); w.writerows(rows)
for t in ("class", "attribute", "operation"):
    x = [y for y in rows if y[1] == t]
    print(t, len(x), *(f"{l}={sum(bool(y[i]) for y in x)} ({100*sum(bool(y[i]) for y in x)/len(x):.0f}%)" for i, l in ((2, "python"), (3, "r"), (4, "netlogo"))))
print("python missing:", [y[0] for y in rows if not y[2]])
