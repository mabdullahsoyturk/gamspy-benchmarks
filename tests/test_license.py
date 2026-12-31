import gamspy as gp
import pytest


def solve(size: int) -> gp.Model:
    m = gp.Container()
    i = gp.Set(m, "i", records=range(size))
    x = gp.Variable(m, "x", type="positive", domain=i)
    limit = gp.Equation(m, "limit", domain=i)
    limit[i] = x[i] >= 1
    model = gp.Model(
        m, "smoke", problem="LP", equations=[limit], sense="min", objective=gp.Sum(i, x)
    )
    model.solve()
    return model


def test_gamspy_solves_a_small_model():
    assert solve(10).objective_value == pytest.approx(10)


@pytest.mark.full_license
def test_license_allows_models_above_the_demo_limits():
    assert solve(3000).objective_value == pytest.approx(3000)


@pytest.mark.global_solver
@pytest.mark.parametrize("solver", ["BARON", "SCIP"])
def test_global_solvers_prove_a_nonconvex_optimum(solver):
    size = 1100
    m = gp.Container()
    i = gp.Set(m, "i", records=range(size))
    x = gp.Variable(m, "x", domain=i)
    x.lo[i], x.up[i] = -1, 2
    model = gp.Model(
        m, "concave", problem="QCP", sense="min", objective=gp.Sum(i, -gp.math.sqr(x))
    )
    model.solve(solver=solver)
    assert model.status == gp.ModelStatus.OptimalGlobal
    assert model.objective_value == pytest.approx(-4 * size)
