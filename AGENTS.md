# Notes for agents

This repo has readable GAMSPy models of classic optimization benchmark problems, one folder for each problem. [README.md](README.md) lists the problems and explains how to run them. [PLAN.md](PLAN.md) holds the decisions and rules, [GLOSSARY.md](GLOSSARY.md) the terms, and [docs/adr/](docs/adr/) the records of larger decisions. Use the terms as GLOSSARY.md defines them, for example *problem*, *instance*, *default instance* and *reference value*.

## Commands

```bash
uv sync                                  # install Python, GAMSPy and the tools
uv run ruff check . && uv run ruff format --check .
uv run pytest -m "not full_license"      # the tests in tests/
uv run pytest minlplib/pooling -m "not full_license"
uv run pytest minlplib -m "not full_license and not download"
```

Without a full GAMSPy license, tests marked `full_license` fail instead of being skipped, so leave them out with `-m` as above. Tests marked `download` fetch their instance first. Tests marked `global_solver` need BARON and SCIP, and are skipped when these solvers are missing.

## Layout

- A library folder, such as `minlplib/`, has a README and one folder for each problem.
- A problem folder has `README.md`, `gamspy_model.py` (with `main()`, and usually `build_model(data)`), usually `data_loader.py`, and `test_<folder>.py`. Problems whose instances are files also have `data/`, `instances.csv` or both. If the license of the data asks for a copy of its text, it is in `DATA_LICENSE`.
- Models import each other by their full name, such as `from minlplib.ac_optimal_power_flow.data_loader import load`.
- `common/` has the code that several problems share. A change there runs the tests of every problem in the pipeline.
- `tests/` tests the shared code, the license and the script in `ci/` that chooses which tests a pipeline runs.
- Downloaded instances go into `.instances/`, which git ignores. Pipelines never download.

## Rules from PLAN.md

In short form:

- Write every model from the problem definition. Source data may come from the GAMS Model Library with attribution, but never its model code or structure.
- No `.mps` imports and no hard-coded coefficients.
- No Python loops to build equations or sums. Loops are fine in parsers and around repeated solves.
- Keep each problem's folder self-contained. `gamspy_model.py` reads from top to bottom.
- Running a model with no arguments solves its default instance, which fits the demo license where possible: 2,000 variables and constraints for linear models, 1,000 for others. If that isn't possible, the README says so.
- Check the model status before reading results.
- Check every model against a reference value (`common/reference.py`), in this order of preference: published, proven, computed, bounded. Integer objectives must match exactly, others within a relative 1e-4. A few tests check the solution itself instead, for example where the objective is constant or the problem only asks for a feasible solution.
- The README of a problem has the description and formulation, the source of the instances with citation and license, the command to run it, and for each tested instance the objective, the reference value and its type, the model size, the solver and the status. No solve times.
- Never commit or print the license in `GAMSPY_LICENSE`.
- PLAN.md also describes how models are reviewed and merged.

## Conventions of this repo

These are not in PLAN.md, but the repo follows them:

- Write in simple English.
- The problems of OR-Library, COPS, MINLPLib and MIPLIB are grouped by kind. PLAN.md lists the groups, and README.md and the library README show them in the same order. A new problem goes into its group in all three files.
