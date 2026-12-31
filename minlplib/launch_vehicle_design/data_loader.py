"""Data of the launch vehicle design problem.

The numbers are from the model `launch` in the GAMS Model Library. There is only one
instance. Weights and thrusts are in thousands of pounds, lengths in feet, speeds in
feet per second and costs probably in millions of dollars.
"""

import math
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Data:
    payload: float
    launches: int
    gravity: float  # average over the flight
    engines: pd.Series  # number of engines of each stage
    airframe_share: pd.Series  # part of the inert weight that is the airframe
    limits: pd.DataFrame  # lower and upper limits of each stage
    instrument_limits: tuple[float, float]  # weight of the instrument unit
    speed_limits: tuple[float, float]  # speed at the end
    engine_research: pd.DataFrame  # terms of the cost of developing an engine
    engine_production: pd.DataFrame  # terms of the cost of building an engine


STAGES = ["stage-1", "stage-2", "stage-3"]


def load() -> Data:
    """Load the only instance."""
    limits = pd.DataFrame(
        {
            # propellant for each pound of inert weight
            "propellant_ratio": [(12, 16), (10, 12), (7, 9)],
            # thrust for each pound of weight at ignition
            "thrust_ratio": [(1.2, 1.4), (0.6, 0.75), (0.7, 0.9)],
            # part of the weight that is left when the propellant is burned
            "mass_fraction": [(0.25, 0.3), (0.24, 0.29), (0.16, 0.21)],
            # seconds that a pound of propellant gives a pound of thrust
            "impulse": [(240, 290), (240, 290), (340, 375)],
            "length": [(125, 150), (75, 100), (50, 70)],
            "inert": [(5, math.inf)] * 3,
            "propellant": [(50, math.inf)] * 3,
            "engine_thrust": [(20, math.inf)] * 3,
            "burn_time": [(100, math.inf)] * 3,
            "speed_gain": [(1000, math.inf)] * 3,
        },
        index=STAGES,
    )

    # Each cost is a sum of terms: factor * (thrust in millions of pounds) ** exponent.
    # The source gives two production terms of the third stage for hundreds of thousands
    # of pounds, so their factors are converted.
    small_engine = [
        (0.0705, 1),
        (-0.01807 * 10**-1.33, -1.33),
        (16.687 * 10**0.498, 0.498),
    ]
    big_engine = [(0.2085, 1), (2.509, 0.736), (0.9744, -0.229)]
    small_research = [(32.591, 0), (181.806, 0.539), (232.57, 0.772)]
    big_research = [(-257.963, 0), (160.99, -0.146), (282.874, 0.648)]
    return Data(
        payload=20,
        launches=10,
        gravity=31.8,
        engines=pd.Series([5, 5, 1], index=STAGES),
        airframe_share=pd.Series([0.5, 0.6, 0.7], index=STAGES),
        limits=limits,
        instrument_limits=(2.5, 4),
        speed_limits=(35_000, 50_000),
        engine_research=_terms([big_research, big_research, small_research]),
        engine_production=_terms([big_engine, big_engine, small_engine]),
    )


def _terms(stages: list[list[tuple[float, float]]]) -> pd.DataFrame:
    """Make a table with a row for each stage and term."""
    return pd.DataFrame(
        [
            (stage, term, factor, exponent)
            for stage, terms in zip(STAGES, stages, strict=True)
            for term, (factor, exponent) in enumerate(terms, start=1)
        ],
        columns=["stage", "term", "factor", "exponent"],
    )
