# Aedes UML Framework

A reproducible, UML-based conceptual modeling framework for *Aedes* mosquito population dynamics, specified using PlantUML.

> **Associated manuscript:**  
> "A Reproducible UML-Based Framework for Conceptual Modeling of *Aedes* Population Dynamics"  
> J. Pečar Ilić, D.K. Hackenberger, T. Djerdj, B.K. Hackenberger (manuscript in preparation)

---

## Overview

This repository provides all materials needed to reproduce and extend the UML conceptual framework described in the manuscript. The framework formalises the structure, life-cycle dynamics, ecological processes, and environmental interactions of *Aedes* population systems as version-controlled, text-based UML diagrams. It supports consistent translation to ordinary differential equation (ODE), stage-structured matrix, and individual-based (IBM) models.

---

## Repository Structure

```
aedes-uml-framework/
├── plantuml/                  # PlantUML source files
│   ├── AedesClassDiagram.puml
│   ├── AedesStateMachine.puml
│   ├── AedesActivityDiagram.puml
│   ├── AedesSequenceDiagram.puml
│   ├── SimplifiedOverview.puml
│   ├── reconstruction/        # UML reconstruction of a published Ae. vexans matrix model
│   └── figures/               # Rendered PNG/PDF/SVG outputs
│
├── figures/                   # High-resolution PNG/PDF copies for manuscript
│
├── code_generators/           # Skeleton code generators
│   ├── generate_python_ode.py     # Python ODE model skeleton (scipy)
│   ├── generate_r_matrix.R        # R stage-structured matrix model skeleton
│   └── generate_netlogo.nls       # NetLogo individual-based model skeleton
│
├── model/                     # Numerical experiment: 18 implementations of one specification
│   ├── aedes_variants.py          # Model variants (Python, NumPy)
│   ├── run_experiments.py         # Runs all experiments, writes results/
│   ├── test_model.py              # Checks of the model code
│   ├── make_figures.py            # Figure of the experiment
│   ├── make_supplement.py         # Builds S6 from results/
│   └── results/                   # Simulation output (CSV, JSON)
│
├── supplementary/             # Supplementary materials
│   ├── S1_questionnaire.md        # Expert evaluation questionnaire
│   ├── S2_uml_lite_guide.md       # UML-lite quick-start guide
│   ├── S3_model_reconstruction.md # Reconstruction of a published matrix model
│   ├── S4_terminology_mapping.md  # Ecological terminology mapping table
│   ├── S5_ci_cd_example.md        # Tier 3 CI/CD demonstration
│   ├── S6_numerical_experiment.pdf # Model description and results of the experiment
│   └── S6_model_code.zip          # Copy of model/ as submitted with S6
│
├── .github/workflows/         # Consistency check and rendering on every push
│
└── scripts/                   # Utility scripts
    ├── check_consistency.py       # Consistency check across the four diagrams
    ├── count_skeletons.py         # Coverage of the class diagram in the skeletons
    ├── skeleton_counts.csv        # Element-by-element result of the count
    ├── render_supplementary.sh    # Render supplementary files to PDF
    ├── render_figures.sh          # Render all PlantUML diagrams
    └── render_figures_path.sh     # Render with custom PlantUML path
```

---

## Numerical experiment

`model/` contains 18 implementations of the larval part of the specification that share all parameters and differ only in choices the diagrams leave open: the form of density dependence, the order of processes within a day, and the variation in stage duration. Parameters are from Tran et al. (2013, doi:10.3390/ijerph10051698) for *Ae. albopictus*; the mortality of dormant eggs is an assumption. The percentages compare model structures and are not forecasts. See `supplementary/S6_numerical_experiment.pdf`.

```bash
pip install numpy matplotlib
python3 model/test_model.py        # a few seconds
python3 model/run_experiments.py   # about 3 minutes on 16 cores
python3 model/make_figures.py
python3 model/make_supplement.py   # needs pdflatex
```

---

## Prerequisites

### Viewing and editing UML diagrams

- [PlantUML](https://plantuml.com/) ≥ 1.2024.3  
- Java 8+ (required by PlantUML)  
- Optional: VS Code with the [PlantUML extension](https://marketplace.visualstudio.com/items?itemName=jebbs.plantuml)

### Rendering diagrams

```bash
# Install PlantUML (Debian/Ubuntu)
sudo apt-get install plantuml

# Or download the JAR directly
wget https://github.com/plantuml/plantuml/releases/latest/download/plantuml.jar
```

### Code generators

| Generator | Language | Requirements |
|-----------|----------|-------------|
| `generate_python_ode.py` | Python 3.8+ | `numpy`, `scipy` |
| `generate_r_matrix.R` | R 4.0+ | `Matrix` package |
| `generate_netlogo.nls` | NetLogo 6.x | [NetLogo](https://ccl.northwestern.edu/netlogo/) |

---

## Quick Start

### 1. Render all UML diagrams

```bash
cd scripts
chmod +x render_figures.sh
./render_figures.sh
```

Rendered images will be placed in `plantuml/figures/`.

### 2. Generate a model skeleton

**Python ODE model:**
```bash
python code_generators/generate_python_ode.py > aedes_ode_model.py
```

**R matrix model:**
```bash
Rscript code_generators/generate_r_matrix.R > aedes_matrix_model.R
```

**NetLogo IBM:**  
Create a new model in NetLogo 6.x, paste the contents of `code_generators/generate_netlogo.nls` into the Code tab, and add `setup` and `go` buttons.

### 3. Check the diagrams

```bash
python3 scripts/check_consistency.py
```

### 4. Explore the UML diagrams

Open any `.puml` file in your PlantUML-enabled editor, or render manually:

```bash
java -jar plantuml.jar plantuml/AedesClassDiagram.puml
```

---

## UML Diagram Descriptions

| Diagram | File | Purpose |
|---------|------|---------|
| Class diagram | `AedesClassDiagram.puml` | System structure: life stages, environment, control |
| State machine | `AedesStateMachine.puml` | Life-cycle transitions and diapause logic |
| Activity diagram | `AedesActivityDiagram.puml` | Daily simulation workflow |
| Sequence diagram | `AedesSequenceDiagram.puml` | Component interactions within one daily time step |
| Simplified overview | `SimplifiedOverview.puml` | Entry-level conceptual summary |

---

## Code Generator Notes

All three generators produce **skeleton code only** — placeholder vital-rate functions are clearly marked with `TODO` comments. They are intended as starting points that users fill in with species- and site-specific parameterisations.

The skeletons implement the same conceptual structure as the UML diagrams:
- Life stages: Egg → Larva → Pupa → Adult (four instars in Python and NetLogo, one larval stage in R)
- Environmental drivers: temperature, photoperiod, precipitation
- Density-dependence: larval carrying capacity
- Control measures: larvicide and adulticide classes in Python only

Coverage of the class diagram is partial; run `python3 scripts/count_skeletons.py` for the counts.

---

## Supplementary Materials

| File | Content |
|------|---------|
| `S1_questionnaire.md` | Structured questionnaire used in the expert usability assessment |
| `S2_uml_lite_guide.md` | Simplified UML notation guide for ecologists without UML background |
| `S3_model_reconstruction.md` | Reconstruction of the *Ae. vexans* model of Lončarić and Hackenberger (2013): explicit statements, open questions, and differences from the reference diagrams |
| `S4_terminology_mapping.md` | Mapping between ecological terminology and UML element types |
| `S5_ci_cd_example.md` | GitHub Actions workflow for the consistency check and diagram rendering |
| `S6_numerical_experiment.pdf` | Model, parameters and results for 18 implementations of one specification; code in `S6_model_code.zip` and `model/` |

---

## Citation

If you use this framework, please cite:

> Pečar Ilić, J., Hackenberger, D.K., Djerdj, T., Hackenberger, B.K. A Reproducible UML-Based Framework for Conceptual Modeling of *Aedes* Population Dynamics. Manuscript in preparation.

---

## License

MIT License. See [LICENSE](LICENSE) for details.

PlantUML is licensed under the GPL. NetLogo is free for non-commercial use.

---

## Contributing

Issues and pull requests are welcome. Please open an issue to discuss proposed changes before submitting a pull request.
