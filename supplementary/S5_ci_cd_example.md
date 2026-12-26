# Supplementary Material S5: Tier 3 CI/CD Demonstration

This document describes the minimal Tier 3 (Advanced) workflow of Section 3 of the manuscript. The workflow is active in the repository (`.github/workflows/render.yml`) and runs on every push and pull request. It does three things:

1. **Consistency check.** `scripts/check_consistency.py` compares the four diagrams. An inconsistency fails the build.
2. **Rendering.** All `.puml` files are rendered to SVG with PlantUML 1.2024.3 and attached to the run as an artifact.
3. **Skeleton test.** The Python skeleton is generated and run, which shows that it executes, not that its output is realistic.

The workflow is a starting point and not a substitute for full UML model verification.

## Workflow

```yaml
name: Verify and render UML diagrams

on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Consistency check across the four diagrams
        run: python3 scripts/check_consistency.py

      - name: Render diagrams (SVG)
        run: |
          sudo apt-get update
          sudo apt-get install -y graphviz
          curl -sSfL -o plantuml.jar https://github.com/plantuml/plantuml/releases/download/v1.2024.3/plantuml-1.2024.3.jar
          java -Djava.awt.headless=true -jar plantuml.jar -tsvg -o "$PWD/rendered" plantuml/*.puml plantuml/reconstruction/*.puml

      - name: Python skeleton runs
        run: |
          pip install numpy scipy
          python3 code_generators/generate_python_ode.py > aedes_ode_model.py
          python3 aedes_ode_model.py

      - uses: actions/upload-artifact@v4
        with:
          name: uml-figures
          path: rendered/
```

## What the consistency check covers

- Every identifier in a guard, condition, or entry action, and every operation used, is declared in the class diagram.
- Every lifeline in the sequence diagram is a class, and every message is an operation of the receiving class (own or inherited).
- Every state that is left by a transition is also entered by one.
- The activity and sequence diagrams process the life stages in the same order.

It therefore detects misspelled identifiers and renames that were not carried through to all diagrams. An earlier version of the diagrams contained both kinds of inconsistency.

## What it does not cover

The check is lexical. It does not detect type errors, violations of multiplicity, or overlapping guards, and it does not show that the diagrams are semantically equivalent or biologically correct. Free text in the activity diagram is not checked. Projects with higher requirements should use a UML model parser and tests of the generated code against known results.

## Possible extensions

| Step | Purpose |
|:------------------------------|:------------------------------------------|
| Rendering the supplementary files with `pandoc` | Keep PDF files synchronized with their sources |
| Running the R and NetLogo skeletons | Extend the execution test to all paradigms |
| Visual comparison of diagrams in pull requests | Make structural changes easier to review |
| Archiving releases on Zenodo | Provide citable versions |
