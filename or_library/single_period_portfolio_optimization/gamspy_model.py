"""Single-period portfolio optimization: a low risk for a given mean return."""

import sys

import gamspy as gp

from or_library.single_period_portfolio_optimization.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()

    # Sets
    i = gp.Set(m, "i", records=data.assets["asset"], description="assets")
    j = gp.Alias(m, "j", i)

    # Parameters
    mean = gp.Parameter(
        m,
        "mean",
        domain=i,
        records=data.assets[["asset", "mean"]],
        description="mean return of an asset",
    )
    deviation = gp.Parameter(
        m,
        "deviation",
        domain=i,
        records=data.assets[["asset", "deviation"]],
        description="standard deviation of the return of an asset",
    )
    correlation = gp.Parameter(
        m,
        "correlation",
        domain=[i, j],
        records=data.correlations,
        description="correlation between the returns of two assets",
    )
    covariance = gp.Parameter(
        m,
        "covariance",
        domain=[i, j],
        description="covariance between the returns of two assets",
    )
    # The returns are in percent here. Otherwise, the variances would be so small that
    # the solver can report portfolios as optimal that aren't.
    covariance[i, j] = correlation[i, j] * (100 * deviation[i]) * (100 * deviation[j])

    # Variables
    share = gp.Variable(
        m,
        "share",
        type="positive",
        domain=i,
        description="share of the money that goes into an asset",
    )
    pick = gp.Variable(
        m,
        "pick",
        type="binary",
        domain=i,
        description="1 if the portfolio has the asset",
    )

    # Equations
    spend_all = gp.Equation(m, "spend_all", description="all money is invested")
    spend_all[...] = gp.Sum(i, share[i]) == 1
    reach_target = gp.Equation(
        m, "reach_target", description="mean return of the portfolio"
    )
    reach_target[...] = gp.Sum(i, mean[i] * share[i]) == data.target
    count_assets = gp.Equation(
        m, "count_assets", description="number of assets in the portfolio"
    )
    count_assets[...] = gp.Sum(i, pick[i]) == data.count
    least_share = gp.Equation(
        m, "least_share", domain=i, description="picked assets have a smallest share"
    )
    least_share[i] = share[i] >= data.least * pick[i]
    most_share = gp.Equation(
        m, "most_share", domain=i, description="other assets have no share"
    )
    most_share[i] = share[i] <= pick[i]

    return gp.Model(
        m,
        "portfolio",
        equations=[spend_all, reach_target, count_assets, least_share, most_share],
        problem="MIQCP",
        sense="min",
        objective=gp.Sum([i, j], covariance[i, j] * share[i] * share[j]),
    )


def get_shares(model: gp.Model) -> dict[int, float]:
    """Return the share of each asset in the portfolio."""
    shares = model.container["share"].toDict()
    return {int(i): share for i, share in shares.items() if share > 1e-6}


def main(name: str = "port1-1000") -> None:
    data = load(name)
    model = build_model(data)
    # A zero gap makes the solver prove the exact optimum.
    model.solve(solver="CPLEX", options=gp.Options(relative_optimality_gap=0))

    if model.status != gp.ModelStatus.OptimalGlobal:
        sys.exit(f"{name} was not solved to optimality: {model.status.name}")

    print(f"{name}: variance {model.objective_value:.6f} for mean {data.target:.6f}")
    for asset, share in get_shares(model).items():
        print(f"  asset {asset}: {share:.1%}")


if __name__ == "__main__":
    main(*sys.argv[1:])
