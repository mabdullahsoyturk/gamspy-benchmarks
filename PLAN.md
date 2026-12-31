# Classic optimization benchmarks in GAMSPy

This file holds the decisions. [README.md](README.md) lists every problem with its model type. Terms are defined in [GLOSSARY.md](GLOSSARY.md).

## Goal

A showcase: someone who searches for a well-known benchmark library should find a readable GAMSPy model for each of its problems. Tests exist to prove the models are right. When readability and test coverage conflict, readability wins.

## Scope

Progress is counted in problems, not instances or formulations.

| Library | Problems | What is included |
|---|---|---|
| [TSPLIB](#tsplib) | 5 | All problem types |
| [QAPLIB](#qaplib) | 1 | Quadratic assignment |
| [PSPLIB](#psplib) | 3 | Single-mode, multi-mode and resource investment |
| [OR-Library](#or-library) | 61 | Every optimization problem hosted there |
| [COPS](#cops) | 22 | Every problem in COPS 3.0 |
| Shared | -1 | Capacitated vehicle routing is in both TSPLIB and OR-Library |
| [MINLPLib](#minlplib) | 106 | Every problem whose source data was found |
| [MIPLIB 2017](#miplib-2017) | 49 | Every problem whose source data was found |
| **Confirmed total** | **246** | |

A problem that can't be finished is marked blocked in this file, with the reason, and doesn't hold up the others. Reasons include missing data, a description too vague to model, or no usable reference value.

## Order of work

1. Repo setup
2. Set covering, which is the template for every other model
3. Symmetric TSP, quadratic assignment, single-mode RCPSP, hanging chain and polygon
4. The rest of OR-Library
5. The rest of TSPLIB, PSPLIB and COPS
6. The search for source data in MINLPLib and MIPLIB
7. The problems found in that search

Work continues through this list without stopping for approval.

## Repository

The repo is developed on the GitLab server of GAMS, which has the whole history. The maintainer decides when it is published on GitHub, where it has a single commit without that history.

~~~text
gamspy-classic-benchmarks/
├── README.md                       # every problem and its model type
├── PLAN.md
├── AGENTS.md                       # short rules and commands for agents
├── GLOSSARY.md
├── LICENSE                         # MIT
├── pyproject.toml
├── .gitlab-ci.yml
├── docs/adr/
├── common/                         # file parsers, download and test helpers
├── tsplib/
│   └── README.md                   # the library: data license, problems, model types
├── qaplib/
├── psplib/
├── or_library/
│   └── set_covering/
│       ├── README.md
│       ├── instances.csv           # name, URL and checksum of each instance
│       ├── data_loader.py          # instance file -> DataFrames
│       ├── gamspy_model.py         # build_model(data) and main()
│       ├── test_set_covering.py
│       └── data/                   # one small instance
├── cops/
├── minlplib/
└── miplib/
~~~

- Our code is MIT-licensed. Instance data keeps its original license.
- Python 3.15 and the latest GAMSPy release on PyPI.
- `main` is protected. Changes go through merge requests with a passing pipeline, except the first commit.

Before publishing on GitHub:

- Confirm that all committed instance data can be redistributed. [docs/data-licenses.md](docs/data-licenses.md) lists the data without a stated license.
- Check the git history and CI job logs for the GAMSPy license or other secrets.
- Link to the repo from the GAMSPy README and documentation.

## Rules for the models

- Write every model from the problem definition. Source data may come from the GAMS Model Library with attribution, but never its model code or structure.
- No `.mps` imports and no hard-coded coefficients.
- No Python loops to build equations or sums. Loops are fine in parsers and around repeated solves, such as iterative subtour elimination.
- Show the most readable standard formulation. Add a second only if it teaches something or is needed to solve real instances.
- Keep each problem's folder self-contained. `gamspy_model.py` reads from top to bottom.
- Running a model with no arguments solves its default instance, which fits the demo license where possible: 2,000 variables and constraints for linear models, 1,000 for others. If that isn't possible, the README says so.
- Check the model status before reading results.

## Data

- Commit one small instance per problem where the terms allow it. If the files of a source have no license, make up a small instance called `example` and download the originals.
- Each problem lists its instances in `instances.csv`, with their URLs and checksums. A library that only offers archives, such as PSPLIB, lists those instead. The others are downloaded into an ignored folder when first used, and their checksums are verified.
- Pipelines never download instances.

## Testing

Every model is checked against a reference value, in this order of preference: published, proven, computed, bounded.

- **Tolerance:** exact for integer objectives, otherwise a relative 1e-4.
- **Merge requests:** run on any runner tagged `linux` and solve one test instance for each changed model and each model that imports it, with a 60-second limit. A change to `common/` runs every model.
- **Before merging, on the development machine:** the parser reads every instance once, and one larger instance is solved with a 30-minute limit. If it isn't solved to optimality, record the gap.
- **No scheduled pipelines.** A GAMSPy release that breaks an existing model is only noticed when a merge request runs that model.
- **When a GAMSPy release breaks a model:** stop merging and report a minimal example. Don't work around it without asking. Every pipeline prints its GAMSPy version.

**Licenses**

- CI reads a CI license from the masked variable `GAMSPY_LICENSE`. Don't mark it as protected, or merge request pipelines won't see it. Never commit or print it.
- Without that variable, tests larger than the demo limits are skipped and reported as skipped. Such a model can merge only if its test passed on the development machine, with the output in the merge request.
- The CI license must be a network license, because the runners run jobs in containers. It includes BARON and SCIP, which can prove optimality for nonconvex NLP and MINLP models. The development machine is not licensed for them, so solves that need them run in the pipeline.

## Writing and review

Claude writes every model. Claude then reviews it in a fresh context, seeing only the problem definition and the code, not the author's reasoning. The reviewer rejects the model unless:

1. The formulation matches the problem definition, worked out before reading the code.
2. The parsed data matches the raw file on spot checks.
3. The reference value matches its cited source.
4. The solution satisfies every constraint, and gives the reported objective, when checked in plain Python without GAMSPy. The reviewer writes this check from the problem definition, not from the model.
5. The model follows the rules above and reads clearly.

Claude merges once the review and the pipeline pass. After two failed rounds of fixes, the merge request stays open, the disagreement is reported and work moves on to the next problem. A failed review is never overridden.

## README for each problem

- Problem description and mathematical formulation
- Instance source, citation and license
- Command to run it
- For each instance tested: objective, reference value and its type, model size, solver and status. No solve times.

## README for each library

- What the library is, with a citation
- Where the data comes from and its license
- For each problem: a link to its README and the model type

## Done when

- Every confirmed problem is either done or blocked with a reason.
- A problem is done when it has a parser, model, README and passing test, and its review has passed.

## Problems

### TSPLIB

Data: [TSPLib.Net](https://github.com/pdrozdowski/TSPLib.Net/tree/5cb1449963fa56176c062ff806eb831dcbc07c54/TSPLIB95), a copy of the whole library. The official site was unreachable in December 2026, but the Internet Archive has its pages with the best known values: [TSP](https://web.archive.org/web/20230519120155/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/STSP.html), [ATSP](https://web.archive.org/web/20230519120135/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/ATSP.html) and [SOP](https://web.archive.org/web/20230519120122/http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/SOP.html).

- **Symmetric TSP**: MTZ, tested on `gr24` (1272), and iterative subtour elimination, tested on `dantzig42` (699). MTZ is too slow for `dantzig42`. Both are downloaded, and the default instance is our own `example` (286).
- **Asymmetric TSP**
- **Hamiltonian cycle**
- **Sequential ordering**
- **Capacitated vehicle routing**. Also covers OR-Library's single-period vehicle routing, whose instances can limit route time.

### QAPLIB

Data: [samiran-kawtikwar/QAPLIB-instances](https://github.com/samiran-kawtikwar/QAPLIB-instances)

- **Quadratic assignment**: quadratic and linearized. Larger instance: `nug12` (578), which the linearized model solves within a minute. Product variables only for facilities with a flow between them keep it at about 6,100 variables. The quadratic model needs CPLEX, because the default solver stops at a local optimum.

### PSPLIB

Data: [single-mode](https://www.om-db.wi.tum.de/psplib/getdata.php?mode=sm) and [multi-mode](https://www.om-db.wi.tum.de/psplib/getdata.php?mode=mm) instances with their best known values. For resource investment, PSPLIB links to the [RIP/max library](https://www.imel.tu-clausthal.de/en/about/departments/operations-management-group/research-and-knowledge-transfer/research-areas/project-generator-progen/max-and-psp/max-library/single-mode-resource-investment-problem-rip/max) of TU Clausthal.

- **Single-mode RCPSP**. Tests: `j301_1` (43) and our own `example` (18). Take the horizon from a feasible schedule to keep the model small: 4,073 binaries at the default 158 periods, 490 at 46.
- **Multi-mode RCPSP**
- **Resource investment**

### OR-Library

Data: [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/info.html) (MIT license). Each link describes the file format.

**Assignment, covering and partitioning**

- [Assignment](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/assigninfo.html). Also solve the LP relaxation (`RMIP`) and compare with the published values in [`assignopt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/assignopt.txt).
- [Generalized assignment](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/gapinfo.html)
- [Set covering](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html). Test: `scp41` (429). Also solve the LP relaxation (`RMIP`) of `scp51`–`scp510` and `scp61`–`scp65`, and compare with the "lscp" values in [`lpopt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/lpopt.txt), except for `scp53`, `scp58` and `scp510`, where that file is wrong.
- [Set partitioning](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/sppinfo.html). Also solve the LP relaxation (`RMIP`) of the same 15 set covering files with equality constraints, and compare with the "lspp" values in [`lpopt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/lpopt.txt).
- [Equitable partitioning](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/eppinfo.html)
- [Graph coloring](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/colourinfo.html)
- [Crew scheduling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/cspinfo.html)
- [Timetabling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/tableinfo.html)
- [Unconstrained binary quadratic programming](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/bqpinfo.html)

**Knapsack and bin packing**

- [Multidimensional knapsack](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mknapinfo.html)
- [Multi-demand multidimensional knapsack](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/mdmkpinfo.html)
- [One-dimensional bin packing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpackinfo.html)
- [Two-dimensional bin packing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpacktwoinfo.html)

**Cutting and packing**

- [Assortment](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/assortinfo.html)
- [Constrained guillotine cutting](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/cgcutinfo.html)
- [Constrained non-guillotine cutting](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ngcutinfo.html)
- [Unconstrained guillotine cutting](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/gcutinfo.html)
- [Strip packing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/stripinfo.html)
- [Unequal circles](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/circleinfo.html)
- [Unequal rectangles](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/rspackinfo.html)
- [Boxes on shelves](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/boxinfo.html)
- [Container loading](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/thpackinfo.html)
- [Container loading with weight restrictions](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/conloadinfo.html)

**Location**

- [Capacitated warehouse location](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html). Test: `cap41` (1,040,444.375)
- [Uncapacitated warehouse location](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/uncapinfo.html)
- [Uncapacitated p-median](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/pmedinfo.html)
- [Capacitated p-median](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/pmedcapinfo.html)
- [p-hub](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/phubinfo.html)

**Scheduling**

- [Job shop](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/jobshopinfo.html). Test: `ft06` (55). Data also in [tamy0612/JSPLIB](https://github.com/tamy0612/JSPLIB)
- [Flow shop](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/flowshopinfo.html)
- [Open shop](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/openshopinfo.html)
- [Hybrid reentrant shop](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/HybridReentrantShop01.html)
- [Lot streaming](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/lotstreaminfo.html)
- [Aircraft landing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/airlandinfo.html)
- [Common due date](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/schinfo.html)
- [Weighted tardiness](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/wtinfo.html)
- [Shift minimization personnel task](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ptaskinfo.html)

**Routing**

- [Single-period vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrpinfo.html). Same problem as TSPLIB's capacitated vehicle routing, so it is counted once.
- [Period vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/periodinfo.html)
- [Site-dependent multi-trip period routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/sdmtpvrpinfo.html)
- [Vehicle routing on a sparse feasibility graph](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrpfeasinfo.html)
- [Two-echelon vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrp2einfo.html)
- [Fixed areas](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/areainfo.html)
- [Fixed routes](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/fixedinfo.html)
- [Period traveling salesman](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/periodtspinfo.html)

**Networks, trees and paths**

- [Capacitated minimal spanning tree](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capmstinfo.html)
- [Edge-weighted k-cardinality tree](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ktreeinfo.html)
- [Concave-cost network flow](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/netflowccinfo.html)
- [Resource-constrained shortest path](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/rcspinfo.html)
- [Euclidean Steiner](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/esteininfo.html)
- [Rectilinear Steiner](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/rsteininfo.html)
- [Steiner problem in graphs](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/steininfo.html)

**Finance**

- [Single-period portfolio optimization](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/portinfo.html)
- [Multi-period portfolio optimization](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/portrebinfo.html)
- [Index tracking](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/indtrackinfo.html)
- [Corporate structuring](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/corpinfo.html)

**Production, energy and other**

- [Lot sizing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/lotsizeinfo.html)
- [Unit commitment](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/unitinfo.html)
- [Ore selection](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ospinfo.html)
- [Airport capacity](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/aircapinfo.html)
- [Data envelopment analysis](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/deainfo.html)

Not separate models: [linear programming](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/lpinfo.html) (LP relaxations of set covering, set partitioning and assignment, tested as part of those models) and [time series forecasting](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/timeinfo.html) (no standard optimization model or published optimum).

### COPS

Reference: [COPS 3.0 report](https://www.mcs.anl.gov/~more/cops/cops3.pdf). JuMP versions: [madsuite-org/COPSBenchmark.jl](https://github.com/madsuite-org/COPSBenchmark.jl).

Values are the best results in the report for the size shown, except polygon. That size is the test instance, unless it takes longer than 60 seconds to solve. Polygon and the three transition state problems need the extra tests described below the table.

| Problem | GAMS version (for reference) | Published value (size) |
|---|---|---|
| Largest small polygon | [`polygon`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_polygon.html) | 0.674981 (6 sides), 0.726868 (8), 0.749137 (10) |
| Electrons on a sphere | [`elec`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_elec.html) | 1,055.18 (`np = 50`) |
| Optimal cam shape | [`camshape`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_camshape.html) | 4.27427 (`n = 800`) |
| Hanging chain | [`chain`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chain.html) | 5.06862 (`nh = 400`) |
| Isomerization of α-pinene | [`pinene`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_pinene.html) | 19.8721 (`nh = 100`) |
| Marine population dynamics | [`popdynm`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_popdynm.html) | 19,746,200 (`nh = 100`) |
| Flow in a channel | [`flowchan`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_flowchan.html) | Constant objective, so test the solution itself |
| Robot arm | [`robot`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_robot.html) | 9.14138 (`nh = 200`) |
| Particle steering | [`lnts`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_lnts.html) | 0.554577 (`nh = 200`) |
| Goddard rocket | [`rocket`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_rocket.html) | 1.01283 (`nh = 400`) |
| Hang glider | [`glider`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_glider.html) | 1,255.05 (`nh = 100`) |
| Catalytic cracking of gas oil | [`gasoil`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gasoil.html) | 0.00523659 (`nh = 100`) |
| Methanol to hydrocarbons | [`methanol`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_methanol.html) | 0.00902229 (`nh = 100`) |
| Catalyst mixing | [`catmix`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_catmix.html) | -0.0480556 (`nh = 100`) |
| Elastic-plastic torsion | [`torsion`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_torsion.html) | -0.418087 (50 × 50) |
| Journal bearing | [`jbearing`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_jbearing.html) | -0.18005 (21 × 21, from CUTEst). The report has -0.154824 (50 × 50), which comes from a mistake in its model. |
| Minimal surface with obstacle | [`minsurf`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_minsurf.html) | 2.51488 (50 × 50) |
| Triangular mesh smoothing | None found | 1,250.45 (`pacman`) |
| Tetrahedral mesh smoothing | None found | 4,826.85 (`duct20`) |
| Lane-Emden transition states | None found | 9.11000 (`m = 20`) |
| Dirichlet transition states | None found | 0.0171464 (`m = 20`) |
| Henon transition states | None found | 125.971 (`m = 40`) |

**Groups in the READMEs**

- Geometry and shapes: Largest small polygon; Electrons on a sphere; Optimal cam shape; Hanging chain
- Parameter estimation: Isomerization of α-pinene; Marine population dynamics; Catalytic cracking of gas oil; Methanol to hydrocarbons
- Optimal control: Robot arm; Particle steering; Goddard rocket; Hang glider; Catalyst mixing
- Boundary value problems: Flow in a channel; Elastic-plastic torsion; Journal bearing; Minimal surface with obstacle
- Mesh smoothing: Triangular mesh smoothing; Tetrahedral mesh smoothing
- Transition states: Lane-Emden transition states; Dirichlet transition states; Henon transition states

**Testing the polygon problem**

Solvers often stop at poor local optima, so a solver reporting success is not enough. The polygon values in the table are from [Bingane (2023)](https://arxiv.org/abs/2009.07893v3), not from the report. Starting from the regular polygon, CONOPT finds them.

- For 6, 8 and 10 sides, compare with the values in the table.
- For 50 and 100 sides, check that the area is at least the best one in the report, which is larger than that of the regular polygon, `n/8 * sin(2π/n)`, and at most the upper bound `n/2 * (sin(π/n) - tan(π/(2n)))`. The first formula is for even `n`. For odd `n`, the upper bound is the exact optimum.

| Sides | Regular polygon | Upper bound | Best in the report |
|---|---|---|---|
| 50 | 0.783333 | 0.784106 | 0.784015 |
| 100 | 0.784881 | 0.785075 | 0.785023 |

**Testing the transition state problems**

These models approximate a mountain pass with a path of `m` points. A coarse path can step over the ridge, so the optimal value is too low for small `m` and rises as `m` grows. Only compare results for the same `m`.

- At the `m` in the table, check that the constraints hold and that the objective is no higher than the published value, within a small tolerance. These are minimization problems, so a lower value is acceptable.
- Check that the objective does not exceed the energy of the mountain pass computed directly on the same mesh, and that it gets closer as `m` grows.

| Problem | Best in the report (`m = 10` / `20` / `40`) | Mountain pass computed directly |
|---|---|---|
| Lane-Emden | 8.49464 / 9.11000 / 9.28489 | 9.34744 |
| Dirichlet | 2.8e-12 / 0.0171464 / 0.0301527 | 0.030212 |
| Henon | 4.26810 / 75.2141 / 125.971 | 132.531 |

The direct values are our own calculations on the COPSBenchmark.jl meshes, not published results. [transition_states.py](common/transition_states.py) computes them.

The COPSBenchmark.jl meshes match the ones used in the report: with CONOPT, the path problem on them reaches the same values as in the report. We checked Lane-Emden with `m = 10` and `20`, Dirichlet with `m = 10` (0.000933495, which two solvers in the report found) and Henon with `m = 20`. These are local optima, so the start matters: for Dirichlet with `m = 10`, the points of a straight path need uneven distances, so that one step jumps over its middle.

- Define the set of path points before the set of nodes. Otherwise, GAMS sorts the points in the order of the node numbers, and `lead` links the wrong ones.
- CONOPT gets stuck in a poor local optimum for Henon when it starts from a straight path. A path across the mountain pass is a better start. For `m = 40`, it even leads to 117.906, which is lower than the best value in the report (125.971).

### MINLPLib

Data: the sources listed in [the findings](docs/research/minlplib.md). MINLPLib itself (CC-BY 4.0) distributes flat instances, so it only provides reference values.

- The 106 problems in the first table of the findings are confirmed. Work through them in that order.
- The doubtful problems and the rejected instances are out of scope, unless better source data turns up.
- Each value there is a suggestion. Check that the instance and the source data agree before using it.

**Groups in the READMEs**

- Chemical and process engineering: Chemical equilibrium of a gas mixture; Multiproduct batch plant design; Heat exchanger network synthesis; Nonsharp distillation sequences; Feed tray location in a distillation column; Hydrodealkylation of toluene; Batch plant design under uncertain demand; Phase equilibrium by Gibbs energy minimization; Phase stability by tangent plane distance; Homogeneous azeotropes; Reactor network synthesis; Batch plant design with intermediate storage; Distillation sequence design; Reactor choice for a product portfolio; Pump configuration; Tank size design
- Pooling, blending and water: Chance-constrained feed mix; Pooling; Generalized pooling; Pooling with emission limits; Multiperiod blending; Water distribution network design; Integrated process water network; Water treatment network design; Water levels of lakes
- Energy and power: Economic load dispatch; Fuel scheduling and unit commitment; Hydrothermal scheduling; Cascaded hydro scheduling; AC optimal power flow; Optimal transmission switching; Nuclear reactor reload pattern; Trigeneration with a heat exchanger network; Gas pipeline design with compressors; Gas transmission in Belgium; Stationary gas network validation
- Economics, finance and marketing: Substitution and structural change; Agricultural sector model; Household consumption and work; Optimal economic growth; Market equilibrium with activity analysis; General equilibrium model of Korea; General equilibrium model of Cameroon; General equilibrium model of India; Social accounting matrix balancing; Energy and economy of the USA; Oil trade and production of OPEC; Worst case of an option portfolio; Product positioning
- Engineering design: Gear train design; Coil spring design; Winding factor of electrical machines; Launch vehicle design; Bulkhead design of an oil tanker; Space truss design
- Scheduling and supply chains: Machine selection in just-in-time flow shops; Cycle stock with few replenishments; Cyclic scheduling of furnaces with decaying performance; Crude oil operations scheduling; Periodic scheduling of continuous multiproduct plants; Cyclic scheduling and control of a multiproduct reactor; Procurement contract selection; Supply chain design with stochastic inventory; Multi-commodity facility location
- Geometry, packing, cutting and layout: Kissing number; Points in a square; Circle packing for a planar graph; Largest inscribed square; Cutting circles from a smallest rectangle; Cutting circles and polygons from a smallest rectangle; Packing ellipsoids in a smallest box; Recursive circle packing; Trim loss minimization; Carton board cutting stock; Single-row facility layout; Farm layout; Safety layout; Constrained layout
- Networks and routing: Road network design; Delay-constrained routing; Telecommunication network design with shared protection; Nonlinear network design; Traveling salesman problem with neighborhoods
- Combinatorics and assignment: Low autocorrelated binary sequences; Maximum determinant of a binary matrix; Bipartite crossing minimization; Minimum partition of a graph; Minimizing breaks in sports tournaments; Maximum cut; Generalized quadratic assignment; Cross-dock door assignment; Radio link frequency assignment; Sensor placement
- Optimal control: Cascading tanks; Hybrid dynamic system control; Particle control with bounded force; Damped spring and mass control; Train control with minimum energy; Spacecraft orientation; Truck and trailer backing up; Parabolic boundary control
- Statistics and science: Maximum likelihood of blood pressure groups; Parameter estimation with errors in all variables; Molecular clusters; Crystal structure from X-ray data; Optimization over a trained Kolmogorov-Arnold network

### MIPLIB 2017

Data: the sources listed in [the findings](docs/research/miplib.md). MIPLIB itself distributes flat instances, so it only provides the reference values.

- The 49 problems in the first table of the findings are confirmed. Work through them in that order.
- The doubtful problems and the rejected instances are out of scope, unless better source data turns up.
- Each value there is a suggestion. Check that the instance and the source data agree before using it.

**Groups in the READMEs**

- Puzzles and recreational mathematics: EnLight puzzle; Squaring the square; Queens that attack at most one other queen; Two copies of each letter at a fixed distance; Two-coloring of Pythagorean triples; Peg solitaire; Packing cubes into the smallest box; Golomb ruler; Fillomino puzzle; Numberlink puzzle
- Graphs and combinatorics: Fast matrix multiplication; Maximum independent set in code graphs; Treewidth of a graph; Pathwidth of a graph; Genus of a graph; Diameter-constrained minimum spanning tree; Assigning people to balanced groups; Free pizza vouchers
- Scheduling and timetabling: Watch schedule for a sailing crew; Cumulative scheduling; Flexible job shop scheduling; Multi-skilled project scheduling; Group, facility and day scheduling; Train rescheduling after a delay; Ship scheduling with tides and tugs; Handball league schedule; Basketball season schedule; Timetable of a small college; Curriculum-based course timetabling; High school timetabling; Nurse rostering
- Routing, logistics and networks: Collecting the most gold within a fuel limit; Minimum number of toll booths; Strengthening roads before an earthquake; Capacitated network design with link modules; Pipe routing in a plant; Maritime inventory routing
- Planning, packing and configuration: Cash management for cash machines; Lot sizing with product families; Bin packing with contiguity; Packing rectangles into the smallest square; Rack configuration
- Data, computing and science: Data-driven scoring systems; Pattern set mining; Linear-to-program synthesis; Decomposition of a radiation therapy matrix; Differential attack on AES; Protein design; Optimal control of opinions
