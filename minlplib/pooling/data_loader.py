"""Data of pooling problems.

The files in the folder data have the numbers of the model `pool` in the GAMS Model
Library. Amounts have no unit in the source.
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Data:
    materials: pd.DataFrame  # price and most available amount
    products: pd.DataFrame  # price, least and most amount
    pools: pd.Series  # size of each pool
    material_qualities: pd.DataFrame  # one column for each quality
    highest_qualities: pd.DataFrame  # one row for each product
    lowest_qualities: pd.DataFrame  # one row for each product, 0 if there is no limit
    material_to_pool: list[tuple[str, str]]
    pool_to_product: pd.Series  # largest flow of each connection
    material_to_product: pd.Series  # largest flow of each connection


def load(name: str) -> Data:
    """Load an instance by its name in the GAMS Model Library."""

    def read(file: str) -> pd.DataFrame:
        table = pd.read_csv(DATA / f"{file}.csv")
        rows = table[table["instance"] == name].drop(columns="instance")
        return rows.set_index(rows.columns[0]).dropna(axis=1, how="all")

    materials, products, pools = read("materials"), read("products"), read("pools")
    if materials.empty:
        raise ValueError(f"Unknown instance: {name}")
    qualities = [column for column in materials if column.startswith("q")]
    highest = products[[f"{quality}_max" for quality in qualities]]
    lowest = read("least_qualities").reindex(
        index=products.index, columns=qualities, fill_value=0
    )

    connections = pd.read_csv(DATA / "connections.csv")
    connections = connections[connections["instance"] == name]
    into_pool = connections["end"].isin(pools.index)
    limits = connections.set_index(["start", "end"])["most"]
    from_pool = connections["start"].isin(pools.index)
    return Data(
        materials=materials[["price", "most"]],
        products=products[["price", "least", "most"]],
        pools=pools["size"],
        material_qualities=materials[qualities],
        highest_qualities=highest.set_axis(qualities, axis=1),
        lowest_qualities=lowest,
        material_to_pool=list(limits[into_pool.to_numpy()].index),
        pool_to_product=limits[from_pool.to_numpy()],
        material_to_product=limits[~(into_pool | from_pool).to_numpy()],
    )
