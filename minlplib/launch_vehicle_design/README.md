# Launch vehicle design

A rocket with three stages carries a payload of 20,000 pounds. Choose the weights, engines and shape of its stages so that the rocket gets fast enough, and developing, building and launching ten of them costs as little as possible.

This is the instance `launch` of MINLPLib [1]. The problem is from a book by Bracken and McCormick [2].

## Formulation

**Sets**

- $`s \in S = \{1, 2, 3\}`$: stages, where stage 1 is at the bottom and burns first
- $`k \in K = \{1, 2, 3\}`$: terms of the engine costs

**Parameters**

- $`w^{\text{pay}}`$: payload (`payload` in the code)
- $`n`$: number of launches (`launches`)
- $`g`$: average gravity (`gravity`)
- $`e_s`$: number of engines (`engines`)
- $`\phi_s`$: part of the inert weight that is the airframe (`airframe_share`)
- $`\rho_{sk}, \beta_{sk}`$: factors and exponents for the cost of developing an engine (`engine_research_factor` and `engine_research_exponent`)
- $`\pi_{sk}, \gamma_{sk}`$: the same for building an engine (`engine_production_factor` and `engine_production_exponent`)

**Variables**

Weights and thrusts are in thousands of pounds. Every variable except the last one has a value for each stage.

- $`x_s`$: weight without propellant (`inert`)
- $`p_s`$: weight of the propellant (`propellant`)
- $`f_s`$: thrust of one engine (`engine_thrust`)
- $`t_s`$: seconds until the stage is empty (`burn_time`)
- $`v_s`$: speed that the stage adds in feet per second (`speed_gain`)
- $`r_s`$: propellant for each pound of inert weight (`propellant_ratio`)
- $`a_s`$: thrust for each pound of weight at ignition (`thrust_ratio`)
- $`m_s`$: part of the weight that is left when the stage is empty (`mass_fraction`)
- $`i_s`$: seconds that a pound of propellant gives a pound of thrust (`impulse`)
- $`l_s`$: length in feet (`length`)
- $`u`$: weight of the instrument unit (`instruments`)

Stage $`s`$ carries itself and everything above it, so its weight at ignition is

```math
w_s = \sum_{s' \ge s} \left( x_{s'} + p_{s'} \right) + u + w^{\text{pay}}
```

**Model**

```math
\begin{aligned}
\min \quad & c^{\text{airframe}} + c^{\text{engine}} + c^{\text{instrument}} + c^{\text{launch}} \\
\text{s.t.} \quad & p_s = r_s x_s && \forall s \in S \\
& e_s f_s = a_s w_s && \forall s \in S \\
& p_s = (1 - m_s) w_s && \forall s \in S \\
& e_s f_s t_s = i_s p_s && \forall s \in S \\
& v_s = g \, i_s \ln (1 / m_s) && \forall s \in S \\
& 35{,}000 \le \sum_{s \in S} v_s \le 50{,}000
\end{aligned}
```

The first three constraints define the ratios, the fourth one gives the burn time, and the fifth one is the rocket equation. All variables have limits, which are in [data_loader.py](data_loader.py). The limits of the ratios describe what the engineers think can be built.

The costs are estimates. The source gives no unit, but they are probably in millions of dollars:

```math
\begin{aligned}
c^{\text{airframe}} &= 5272.77 \sum_{s \in S} \frac{(\phi_s x_s)^{1.2781} \, m_s^{2.4242} \, (e_s f_s)^{0.38745}}{x_s^{0.1959} \, p_s^{0.9904}} + 0.185214 \, n^{0.9} \sum_{s \in S} \frac{(\phi_s x_s)^{0.3322} \, p_s^{0.2362} \, l_s^{0.1079} \, e_s^{0.1616}}{m_s^{1.5935}} \\
c^{\text{engine}} &= \sum_{s \in S} \sum_{k \in K} \rho_{sk} \left( \frac{f_s}{1000} \right)^{\beta_{sk}} + \sum_{s \in S} (e_s n)^{0.93} \sum_{k \in K} \pi_{sk} \left( \frac{f_s}{1000} \right)^{\gamma_{sk}} \\
c^{\text{instrument}} &= 10.35 \left( h - 35.5 \right) + n^{0.9} h \quad \text{with } h = 0.015822 \, (1000 u)^{0.786} \\
c^{\text{launch}} &= 8.5 \, n \left( \frac{3}{1000} \sum_{s \in S} p_s \right)^{0.46}
\end{aligned}
```

In the first two lines, the first sum is the cost of development and the second one that of production. The estimate for the instrument unit is negative for light units, as in the source.

The model is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/launch_vehicle_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `launch` | 31 | 17 | 2,257.80 | 2,257.80 [1] | Published |

MINLPLib lists a lower bound that is equal to this value, so the solution is a global optimum.

The best rocket is as light as the limits allow: the mass fractions and propellant ratios are at their upper limits, and the thrust ratios at their lower ones. It needs 2,179, 566 and 145 thousand pounds of propellant.

The impulses don't affect the cost. Our solution gets faster than necessary with them, so other impulses, burn times and speeds are just as good.

## Source

- **Problem:** Bracken and McCormick [2], chapter 7. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`launch`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_launch.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`launch`](https://www.minlplib.org/launch.html).
2. J. Bracken and G. P. McCormick, *Selected Applications of Nonlinear Programming*, John Wiley and Sons, New York (1968), pages 58-82.
