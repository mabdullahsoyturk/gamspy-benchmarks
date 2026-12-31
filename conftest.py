"""Skip tests that can't run, and report them as skipped.

In pipelines, these are tests that need a missing license or a downloaded instance.
Elsewhere, only tests that need BARON and SCIP are skipped when those are missing.
"""

import os

import gamspy_base
import pytest
from gamspy.utils import getInstalledSolvers


def pytest_collection_modifyitems(items):
    in_pipeline = bool(os.environ.get("CI"))
    unlicensed = in_pipeline and not os.environ.get("GAMSPY_LICENSE")
    # A pipeline with a license must have both solvers, so there a missing solver
    # fails the test instead of skipping it.
    installed = in_pipeline or {"BARON", "SCIP"} <= set(
        getInstalledSolvers(gamspy_base.directory)
    )

    for item in items:
        if in_pipeline and item.get_closest_marker("download"):
            item.add_marker(pytest.mark.skip(reason="pipelines never download"))
        full = item.get_closest_marker("full_license")
        global_solver = item.get_closest_marker("global_solver")
        if unlicensed and (full or global_solver):
            item.add_marker(pytest.mark.skip(reason="GAMSPY_LICENSE is not set"))
        elif global_solver and not installed:
            item.add_marker(pytest.mark.skip(reason="BARON and SCIP not installed"))
