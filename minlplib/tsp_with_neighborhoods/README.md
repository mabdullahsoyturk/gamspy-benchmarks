# Traveling salesman problem with neighborhoods

Find the shortest round trip through some places. Each place is not a point but an ellipse, and it is enough to visit any point in it. So the order of the places and the points have to be chosen together. The source uses this for a robot that has several tasks and can do each one from different positions.

These are the instances `tspn05` to `tspn15` of MINLPLib [1]. The number says how many ellipses there are.

## Formulation

**Sets**

- $`i, j \in I`$: places
- $`d \in D = \{x, y\}`$: directions
- $`S \subset I`$: subtours, which are separate round trips through only some places

**Parameters**

- $`c_{id}, r_{id}`$: center and radius of the ellipse in each direction (`center` and `radius` in the code)
- $`l_{ij}, u_{ij}`$: no way between the two ellipses is shorter or longer than this (`shortest` and `longest`)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if the tour goes between the two places (`use`)
- $`p_{id}`$: point that is visited (`point`)
- $`e_{ij} \ge 0`$: distance of the two points, or more if the way isn't used (`distance`)
- $`w_{ij} \ge 0`$: length of the way, or 0 if it isn't used (`length`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i < j} w_{ij} \\
\text{s.t.} \quad & \sum_{j < i} x_{ji} + \sum_{j > i} x_{ij} = 2 && \forall i \in I \\
& \sum_{i, j \in S,\ i < j} x_{ij} \le |S| - 1 && \forall S \\
& \sum_{d \in D} \left( \frac{p_{id} - c_{id}}{r_{id}} \right)^2 \le 1 && \forall i \in I \\
& \sum_{d \in D} (p_{id} - p_{jd})^2 \le e_{ij}^2 && \forall i < j \\
& w_{ij} \ge e_{ij} - u_{ij} (1 - x_{ij}) && \forall i < j \\
& w_{ij} \ge l_{ij} x_{ij} && \forall i < j
\end{aligned}
```

The constraints say, in order:

1. The tour comes to each place and leaves it.
2. There are no subtours.
3. Each point is inside its ellipse.
4. This is at least the distance of the two points.
5. If the way is used, its full length counts.
6. This one isn't needed, but it helps the solver.

There are too many possible subtours for all constraints of the second kind. So the code starts without them. It solves the model, forbids the subtours in the solution, and repeats this until there is only one tour.

The source multiplies $`x_{ij}`$ with the distance, which is not convex. Our model is convex except for the binary variables, so CPLEX can prove that a tour is the shortest.

## Run it

```bash
uv run python minlplib/tsp_with_neighborhoods/gamspy_model.py            # tspn05
uv run python minlplib/tsp_with_neighborhoods/gamspy_model.py tspn15
```

All instances fit the demo license. The ellipses are in the folder [data](data), so there is no `instances.csv`.

## Results

CPLEX proved that all these tours are optimal. The constraints include those for the subtours that were found.

| Instance | Places | Variables | Constraints | Length | Reference value | Type |
|---|---|---|---|---|---|---|
| `tspn05` | 5 | 40 | 40 | 191.255 | 191.255 [1, 2] | Published |
| `tspn08` | 8 | 100 | 104 | 290.567 | 290.567 [1, 2] | Published |
| `tspn10` | 10 | 155 | 158 | 225.126 | 225.126 [1, 2] | Published |
| `tspn12` | 12 | 222 | 226 | 265.858 | 265.858 [2] | Published |
| `tspn15` | 15 | 345 | 354 | 334.292 | 334.292 [2] | Published |

MINLPLib has smaller values for the last two: 262.647 for `tspn12` and 327.139 for `tspn15`. But these are not tours. The instances in MINLPLib only have two and four subtour constraints, because the authors add the others while their solver runs. With only these constraints, our model has the same values as MINLPLib, and its solutions consist of three and two separate round trips. A test checks this.

## Source

- **Problem and data:** Gentilini [2]. The numbers are from the files `tspn5.dat` to `tspn15.dat`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **Paper:** Gentilini, Margot and Shimada [3]. We had no access to it.

References:

1. MINLPLib, instances [`tspn05`](https://www.minlplib.org/tspn05.html), [`tspn08`](https://www.minlplib.org/tspn08.html), [`tspn10`](https://www.minlplib.org/tspn10.html), [`tspn12`](https://www.minlplib.org/tspn12.html) and [`tspn15`](https://www.minlplib.org/tspn15.html).
2. I. Gentilini, "MINLP approach for the TSPN (Traveling Salesman Problem with Neighborhoods)", [minlp.org, problem 124](https://www.minlp.org/library/problem/index.php?i=124) (2011).
3. I. Gentilini, F. Margot and K. Shimada, "The Traveling Salesman Problem with Neighborhoods: MINLP Solution", *Optimization Methods and Software* 28, 2 (2013), pages 364-378.
