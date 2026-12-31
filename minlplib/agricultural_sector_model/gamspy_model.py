"""Agricultural sector model: what the farms of a region grow, sell and trade."""

import sys

import gamspy as gp

from minlplib.agricultural_sector_model.data_loader import Data, load


def build_model(data: Data) -> gp.Model:
    m = gp.Container()
    crops, market = data.crops, data.market

    # Sets
    t = gp.Set(m, "t", records=data.work.index, description="months")
    s = gp.Set(m, "s", records=["winter", "summer"], description="seasons")
    r = gp.Set(m, "r", records=data.feed.columns, description="recipes for feed")
    c = gp.Set(m, "c", records=crops.index, description="crops")
    season = gp.Set(
        m,
        "season",
        domain=[c, s],
        records=list(crops["season"].items()),
        description="season in which crop c is planted",
    )
    sold = gp.Set(
        m, "sold", domain=c, records=market.index, description="crops that people buy"
    )
    exported = gp.Set(
        m,
        "exported",
        domain=c,
        records=market.index[market["export price"].notna()],
        description="crops that can be exported",
    )
    imported = gp.Set(
        m,
        "imported",
        domain=c,
        records=market.index[market["import price"].notna()],
        description="crops that can be imported",
    )

    # Parameters
    def of_crop(name, records, description):
        return gp.Parameter(m, name, domain=c, records=records, description=description)

    crop_yield = of_crop("crop_yield", crops["yield"], "tons per hectare")
    cash_cost = of_crop("cash_cost", crops["cash cost"], "dollars per hectare")
    export_price = of_crop(
        "export_price", market["export price"].dropna(), "dollars per ton"
    )
    import_price = of_crop(
        "import_price", market["import price"].dropna(), "dollars per ton"
    )
    land_use = gp.Parameter(
        m,
        "land_use",
        domain=[t, c],
        records=data.land_use,
        uels_on_axes=True,
        description="part of month t in which crop c is on the field",
    )
    work = gp.Parameter(
        m,
        "work",
        domain=[t, c],
        records=data.work,
        uels_on_axes=True,
        description="days of work in month t for a hectare of crop c",
    )
    clover = gp.Parameter(
        m,
        "clover",
        domain=r,
        records=data.feed.loc["clover"],
        description="tons of clover for an animal with recipe r",
    )
    straw = gp.Parameter(
        m,
        "straw",
        domain=r,
        records=data.feed.loc["straw"],
        description="tons of straw for an animal with recipe r",
    )

    # People buy a crop at the price where demand is on a line through the observed
    # price and demand, with the slope that the elasticity gives.
    gradient = of_crop(
        "gradient",
        market["price"] / (market["demand"] * market["elasticity"]),
        "change of the price for each ton sold",
    )
    top_price = of_crop(
        "top_price",
        market["price"] * (1 - 1 / market["elasticity"]),
        "price at which nobody buys crop c",
    )

    # Variables
    def variable(name, domain, description):
        return gp.Variable(
            m, name, type="positive", domain=domain, description=description
        )

    area = variable("area", c, "land for crop c")
    animals = variable("animals", r, "animals that are fed with recipe r")
    family_work = variable("family_work", t, "days that families work in month t")
    hired_work = variable("hired_work", t, "days that others work in month t")
    tractor = variable("tractor", s, "land plowed by tractors in season s")
    consumption = variable("consumption", c, "tons of crop c that people buy")
    exports = variable("exports", c, "tons of crop c that are exported")
    imports = variable("imports", c, "tons of crop c that are imported")
    family_work.up[t] = data.family_days * data.farms

    # Equations
    enough_land = gp.Equation(
        m, "enough_land", domain=t, description="the crops of month t fit on the farms"
    )
    enough_land[t] = gp.Sum(c, land_use[t, c] * area[c]) <= data.farms * data.farm_size

    enough_work = gp.Equation(
        m, "enough_work", domain=t, description="all work of month t is done"
    )
    enough_work[t] = (
        gp.Sum(c, work[t, c] * area[c]) + data.animal_days * gp.Sum(r, animals[r])
        <= family_work[t] + hired_work[t]
    )

    enough_plowing = gp.Equation(
        m, "enough_plowing", domain=s, description="animals or tractors plow the land"
    )
    enough_plowing[s] = (
        gp.Sum(season[c, s], area[c])
        <= data.animal_plowing * gp.Sum(r, animals[r]) + tractor[s]
    )

    enough_clover = gp.Equation(
        m, "enough_clover", description="the animals have enough clover"
    )
    enough_clover[...] = (
        gp.Sum(r, clover[r] * animals[r]) <= crop_yield["clover"] * area["clover"]
    )

    enough_straw = gp.Equation(
        m, "enough_straw", description="the animals have enough straw from the wheat"
    )
    enough_straw[...] = (
        gp.Sum(r, straw[r] * animals[r]) <= data.straw_yield * area["wheat"]
    )

    crop_balance = gp.Equation(
        m, "crop_balance", domain=c, description="crop c is bought or exported"
    )
    crop_balance[sold[c]] = (
        crop_yield[c] * area[c] + imports[c].where[imported[c]]
        == consumption[c] + exports[c].where[exported[c]]
    )

    # The area below the demand line is what the crops are worth to the buyers.
    value = gp.Sum(
        sold[c],
        top_price[c] * consumption[c] + gradient[c] * gp.math.sqr(consumption[c]) / 2,
    )
    trade = gp.Sum(exported[c], export_price[c] * exports[c]) - gp.Sum(
        imported[c], import_price[c] * imports[c]
    )
    cost = (
        gp.Sum(c, cash_cost[c] * area[c])
        + gp.Sum(t, data.family_wage * family_work[t] + data.hired_wage * hired_work[t])
        + gp.Sum(s, data.tractor_cost * tractor[s])
    )
    return gp.Model(
        m,
        "agricultural_sector_model",
        equations=m.getEquations(),
        problem="QCP",
        sense="max",
        objective=value + trade - cost,
    )


def main() -> None:
    model = build_model(load())
    model.solve()

    # The model is convex, so every local optimum is also a global one.
    if model.status not in (gp.ModelStatus.OptimalLocal, gp.ModelStatus.OptimalGlobal):
        sys.exit(f"No optimum found: {model.status.name}")

    print(f"Surplus: {model.objective_value:.8g} thousand dollars")
    for crop, area in model.container["area"].toDict().items():
        print(f"{crop}: {area:.0f} thousand hectares")


if __name__ == "__main__":
    main()
