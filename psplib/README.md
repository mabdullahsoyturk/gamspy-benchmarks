# PSPLIB

[PSPLIB](https://www.om-db.wi.tum.de/psplib/) is a library of project scheduling problems with limited resources, by Rainer Kolisch and Arno Sprecher [1]. It has sets of projects with 10 to 120 jobs, and the optimal or best known values for them.

This folder has GAMSPy models for 3 of its problems. Each one reads its instance data and checks its result against a reference value. Each problem has its own README with the formulation, the results and the sources.

## Data and license

Single-mode and multi-mode RCPSP read the files of PSPLIB, with a shared reader in [common/psplib.py](../common/psplib.py). PSPLIB has no files for resource investment, but links to the RIP/max library at TU Clausthal, which this problem uses. We found no license on either site, so the default instance of each problem is a small one that we made up.

## Problems

| Problem | Model type |
|---|---|
| [Single-mode RCPSP](single_mode_rcpsp/README.md) | MIP |
| [Multi-mode RCPSP](multi_mode_rcpsp/README.md) | MIP |
| [Resource investment](resource_investment/README.md) | MIP |

The default run is the run without arguments, `uv run python psplib/<problem>/gamspy_model.py`, which solves the default instance. This instance is in the repo. We checked it with GAMSPy 1.31.1 and its demo license, which allows 2,000 variables and 2,000 constraints for linear models and 1,000 for others. The default run fits this license for all 3 problems. The README of each problem says which instances need a full license.

## References

1. R. Kolisch and A. Sprecher, ["PSPLIB - A project scheduling problem library"](https://doi.org/10.1016/S0377-2217(96)00170-1), *European Journal of Operational Research* 96 (1997), 205–216.
