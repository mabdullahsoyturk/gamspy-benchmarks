# Hydrothermal scheduling

A steam plant and a hydro plant supply a region with power. Steam needs fuel, and water is free but limited by what flows into a reservoir. Decide for six periods of 12 hours how much power each plant produces, so that the fuel costs as little as possible.

This is the instance `hydro` of MINLPLib [1]. The problem is an example in a textbook by Wood and Wollenberg [2].

## Formulation

**Sets**

- $`t \in T`$: periods

**Parameters**

- $`d_t`$: demand in period $`t`$ in MW (`demand` in the code)
- $`h`$: length of a period in hours (`hours`)
- $`\pi`$: price of a unit of heat (`fuel_price`)
- $`a_0, a_1, a_2`$: heat used per hour, fixed, for each MW and for each MW² (`fuel_fixed`, `fuel_linear` and `fuel_quadratic`)
- $`l`$: power of the hydro plant that is lost on the way to the customers, for each MW² (`loss`)
- $`w_0, w_1`$: water used per hour, fixed and for each MW (`water_fixed` and `water_linear`)
- $`r`$: water that flows into the reservoir per hour (`inflow`)
- $`V_0`$: water in the reservoir at the start (`first_volume`)
- $`\underline{V}, \overline{V}`$: least and most water in the reservoir (`volume_min` and `volume_max`)
- $`\underline{S}, \overline{S}, \overline{H}`$: limits of the power of the plants (`steam_min`, `steam_max` and `hydro_max`)

Water is measured in acre-feet.

**Variables**

- $`s_t`$, $`p_t`$: power of the steam plant and the hydro plant in period $`t`$ in MW (`steam` and `hydro`)
- $`v_t`$: water in the reservoir at the end of period $`t`$ (`volume`), where $`v_0 = V_0`$

**Model**

```math
\begin{aligned}
\min \quad & \pi h \sum_{t \in T} \left( a_0 + a_1 s_t + a_2 s_t^2 \right) \\
\text{s.t.} \quad & s_t + p_t \ge d_t + l p_t^2 && \forall t \in T \\
& v_t = v_{t-1} + h \left( r - w_0 - w_1 p_t \right) && \forall t \in T \\
& \underline{S} \le s_t \le \overline{S}, \quad 0 \le p_t \le \overline{H}, \quad \underline{V} \le v_t \le \overline{V} && \forall t \in T
\end{aligned}
```

The first constraint covers the demand and the losses. The second one keeps track of the water. As in the source, the hydro plant uses the fixed amount of water even without producing power.

The model is convex, so every local optimum is a global one.

## Run it

```bash
uv run python minlplib/hydrothermal_scheduling/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Fuel cost | Reference value | Type |
|---|---|---|---|---|---|
| `hydro` | 18 | 12 | 727,824.03 | 727,824.03 (4,366,944.16 [1] divided by 6) | Published |

The published value is six times as high as the fuel cost. The instance multiplies the cost by the hours of a period, 12, and then again by the number of periods, 6, although it already adds up all periods. We take this for a mistake and leave out the second factor. It doesn't change which solution is the best one, and the test multiplies our result by 6 before comparing.

The reservoir falls to its lower limit in period 4, which has the highest demand, and again at the end.

## Source

- **Problem:** Wood and Wollenberg [2].
- **Data:** the model [`hydro`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_hydro.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`hydro`](https://www.minlplib.org/hydro.html).
2. A. J. Wood and B. F. Wollenberg, *Power Generation, Operation and Control*, John Wiley and Sons (1984), example problem 7B, page 202.
