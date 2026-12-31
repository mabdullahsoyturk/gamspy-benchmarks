# Gear train design

Two pairs of gears connect a driving shaft to a driven shaft. The driven shaft should make one turn for every 6.931 turns of the driving shaft. Each gear has 12 to 60 teeth. Choose the numbers of teeth so that the gear ratio is as close as possible to 1 / 6.931.

This is the problem of the instances `gear`, `gear2`, `gear3` and `gear4` of MINLPLib [1]. The GAMS Model Library takes it from a paper by Deb and Goyal [2].

## Formulation

If the driving gears have $`a`$ and $`b`$ teeth and the driven gears $`c`$ and $`d`$, the gear ratio is $`ab / (cd)`$. The direct model minimizes $`| ab / (cd) - \rho |`$ over four integers. It is nonconvex, and solvers without global search get stuck: from the start (12, 12, 60, 60), SBB stops at an error almost three times as large as the best one.

This model uses logarithms instead, which turn the products and the quotient into sums. A binary variable for every possible number of teeth then makes the model linear.

**Sets**

- $`g \in G`$: gears, two driving and two driven ones
- $`n \in N`$: numbers of teeth, from 12 to 60

**Parameters**

- $`\rho = 1 / 6.931`$: required gear ratio (`ratio` in the code)
- $`s_g`$: 1 for a driving gear and -1 for a driven one (`side`)

**Variables**

- $`x_{gn} \in \{0, 1\}`$: 1 if gear $`g`$ has $`n`$ teeth (`choose`)
- $`e^+, e^- \ge 0`$: error if the ratio is too high or too low (`too_high` and `too_low`)

**Model**

```math
\begin{aligned}
\min \quad & e^+ + e^- \\
\text{s.t.} \quad & \sum_{n \in N} x_{gn} = 1 && \forall g \in G \\
& 10{,}000 \left( \sum_{g \in G} \sum_{n \in N} s_g \ln(n) \, x_{gn} - \ln \rho \right) = e^+ - e^-
\end{aligned}
```

The objective is the error of the logarithm of the ratio, multiplied by 10,000. For small errors, it is almost exactly the relative error of the ratio, so the same gears are the best ones. The test confirms this by trying all choices.

The best error is tiny, so the tolerances of the solver matter. By default, a binary variable may be off by 0.00001, which would change the ratio by more than that error. The code therefore sets this tolerance to 0.

## Run it

```bash
uv run python minlplib/gear_train_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CPLEX proved that the solution is optimal.

| Instance | Variables | Constraints | Error of the ratio, times a million | Reference value | Type |
|---|---|---|---|---|---|
| `gear4` | 198 | 5 | 1.64343 | 1.64343 [1] | Published |

The driving gears have 16 and 19 teeth, and the driven gears 43 and 49. The gear ratio is 304 / 2,107 = 0.144280968, and the required one is 0.144279325.

The other three instances minimize the square of the error. Their best solutions on MINLPLib have a value of 2.7e-12, which is the square of the error above. The pages show it rounded to 0.

## Source

- **Problem:** Deb and Goyal [2].
- **Data:** the model [`gear`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_gear.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the three numbers are used here.

References:

1. MINLPLib, instance [`gear4`](https://www.minlplib.org/gear4.html).
2. K. Deb and M. Goyal, "Optimizing Engineering Designs Using a Combined Genetic Search", *Proceedings of the Seventh International Conference on Genetic Algorithms* (1997), pages 521-528.
