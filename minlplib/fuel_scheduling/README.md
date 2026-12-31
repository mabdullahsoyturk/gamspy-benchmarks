# Fuel scheduling and unit commitment

A power company has a unit that burns oil and a group of other units. The oil is already paid for and delivered at a fixed rate, and it is stored in a tank. Decide for three periods when the oil unit runs and with how much power, so that the demand is covered and the other units cost as little as possible.

This is the instance `fuel` of MINLPLib [1]. The problem is from a textbook by Wood and Wollenberg [2]. In contrast to [unit commitment](../../or_library/unit_commitment/README.md), the fuel is limited: burning too much oil early leaves too little for later.

## Formulation

**Sets**

- $`t \in T`$: periods. As in the source, costs, oil use and deliveries are given for a whole period.

**Parameters**

- $`d_t`$: demand in period $`t`$ in MW (`demand` in the code)
- $`l`$, $`u`$: least and most power of the running oil unit in MW (`oil_unit_min` and `oil_unit_max`)
- $`a_0, a_1, a_2`$: oil burned in a period, for running at all, for each MW and for each MW² (`oil_fixed`, `oil_linear` and `oil_quadratic`)
- $`V_0`$, $`V`$, $`V_T`$: oil at the start, size of the tank and least oil at the end (`first_stock`, `tank_size` and `last_stock`)
- $`f`$: oil delivered in each period (`delivery`)
- $`L`$, $`U`$: least and most power of the other units in MW (`other_min` and `other_max`)
- $`c_0, c_1, c_2`$: cost of the other units in a period, fixed, for each MW and for each MW² (`other_fixed`, `other_linear` and `other_quadratic`)

**Variables**

- $`y_t \in \{0, 1\}`$: 1 if the oil unit runs in period $`t`$ (`on`)
- $`p_t \ge 0`$: power of the oil unit in MW (`oil_power`)
- $`q_t`$: power of the other units in MW (`other_power`)
- $`b_t \ge 0`$: oil burned in period $`t`$ (`burned`)
- $`v_t`$: oil in the tank at the end of period $`t`$ (`stock`), where $`v_0 = V_0`$

**Model**

```math
\begin{aligned}
\min \quad & \sum_{t \in T} \left( c_0 + c_1 q_t + c_2 q_t^2 \right) \\
\text{s.t.} \quad & p_t + q_t \ge d_t && \forall t \in T \\
& l y_t \le p_t \le u y_t && \forall t \in T \\
& b_t \ge a_0 y_t + a_1 p_t + a_2 p_t^2 && \forall t \in T \\
& v_t = v_{t-1} + f - b_t && \forall t \in T \\
& L \le q_t \le U, \quad 0 \le v_t \le V && \forall t \in T \\
& v_{|T|} \ge V_T
\end{aligned}
```

The third constraint should be an equation, because the unit burns exactly the oil that it needs. With an equation, the model isn't convex. The inequality also allows burning more, so the model has all solutions of the exact one and possibly some more. Its best solution burns exactly what is needed, which the test checks. That makes it the best solution of the exact problem, too.

With the inequality, the model is convex except for the binary variables, and CPLEX can prove the optimum.

## Run it

```bash
uv run python minlplib/fuel_scheduling/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CPLEX proved that the solution is optimal.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `fuel` | 15 | 15 | 8,566.12 | 8,566.12 [1] | Published |

The oil unit runs in all three periods, with 251, 354 and 313 MW. At the end, exactly the required 2,000 units of oil are left.

## Source

- **Problem:** Wood and Wollenberg [2].
- **Data:** the model [`fuel`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_fuel.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`fuel`](https://www.minlplib.org/fuel.html).
2. A. J. Wood and B. F. Wollenberg, *Power Generation, Operation and Control*, John Wiley and Sons (1984). The GAMS Model Library cites example problem 4E on pages 85-88, which is also its source for [economic load dispatch](../economic_load_dispatch/README.md), so the exact place may be another one.
