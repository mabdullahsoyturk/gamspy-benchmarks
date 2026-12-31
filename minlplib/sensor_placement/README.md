# Sensor placement

Some sensors can be placed to cover a line. Each placed sensor has a fixed cost and covers a part of the line. It also needs energy, and the cost of this energy grows with the square of the part. Decide which sensors to place and how much each one covers, so that the cost is least.

This problem is also in MINLPLib, as the instances `radar` [1]. It is from Agnetis, Grande and Pacifici [2].

## Formulation

**Sets**

- $`I`$: sensors
- $`T`$: pairs of a sensor and the next one with the same costs (`twins` in the code)

**Parameters**

- $`c_i`$: cost of placing a sensor (`fixed`)
- $`a_i`$: cost of the energy if the sensor covers the whole line (`energy`)

The problem has the variables $`x_i \in [0, 1]`$, the part of the line that a sensor covers, and $`y_i \in \{0, 1\}`$, 1 if it is placed (`use`):

```math
\begin{aligned}
\min \quad & \sum_{i \in I} (c_i y_i + a_i x_i^2) \\
\text{s.t.} \quad & \sum_{i \in I} x_i = 1 \\
& x_i \le y_i && \forall i
\end{aligned}
```

**Model**

If we know which sensors are placed, the best parts are easy to find: each one is proportional to $`1/a_i`$. Then the energy costs $`1 / \sum_i (y_i / a_i)`$. So the model doesn't need the variables $`x_i`$. Instead, it has two others:

- $`s \ge 0`$: strength of all placed sensors together (`strength`)
- $`e \ge 0`$: cost of the energy (`total_energy`)

```math
\begin{aligned}
\min \quad & \sum_{i \in I} c_i y_i + e \\
\text{s.t.} \quad & s = \sum_{i \in I} \frac{y_i}{a_i} \\
& e s \ge 1 \\
& y_j \le y_i && \forall (i, j) \in T
\end{aligned}
```

The constraints say, in order:

1. Each placed sensor adds to the strength.
2. The energy is enough to cover the whole line.
3. If sensors have the same costs, the first ones are placed first. This only removes equal solutions.

The model is convex, except for the binary variables. The code divides all energy costs by the smallest one, because some of them are very large.

## Run it

```bash
uv run python minlplib/sensor_placement/gamspy_model.py                    # example
uv run python minlplib/sensor_placement/gamspy_model.py p01_50
uv run python minlplib/sensor_placement/gamspy_model.py radar-3000-10-a-8
```

[example](data/example.rdr) is a small instance that we made up, with 12 sensors. It fits the demo license, and so do the instances with 50 or 100 sensors. The ones with 2,000 or 3,000 sensors need a full license. The code downloads all instances except `example` when they are first used.

## Results

CPLEX proved that these solutions are optimal, with a relative gap of at most 0.0001%.

| Instance | Sensors | Placed | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `example` | 12 | 4 | 14 | 11 | 31 | 31 | Computed |
| `p01_50` | 50 | 4 | 52 | 38 | 53.811537 | 53.811537 | Computed |
| `s07_100` | 100 | 3 | 102 | 90 | 233.846 | 233.846 | Proven |
| `radar-2000-10-a-6` | 2,000 | 1 | 2,002 | 1,963 | 2,639 | 2,639 [1] | Published |
| `radar-3000-10-a-8` | 3,000 | 58 | 3,002 | 2,951 | 1,039 | 1,039 [1] | Published |
| `radar-3000-500-1000-0` | 3,000 | 1,377 | 3,002 | 2,041 | 3,010,860.65 | 3,010,860.65 | Proven |

For `example` and `p01_50`, a test compares the cost with the best one of all possible combinations.

## Source

- **Problem and data:** the [collection](https://commalab.di.unipi.it/datasets/RDR/) of CommaLAB at the University of Pisa [2, 3]. It has 186 instances. We found no license for them.

References:

1. MINLPLib, instances [`radar-2000-10-a-6_lat_7`](https://www.minlplib.org/radar-2000-10-a-6_lat_7.html) and [`radar-3000-10-a-8_lat_7`](https://www.minlplib.org/radar-3000-10-a-8_lat_7.html).
2. A. Agnetis, E. Grande and A. Pacifici, "Demand allocation with latency cost functions", *Mathematical Programming* 132 (2012), 277–294.
3. A. Frangioni, F. Furini and C. Gentile, "Approximated perspective relaxations: a project and lift approach", *Computational Optimization and Applications* 63 (2016), 705–735.
