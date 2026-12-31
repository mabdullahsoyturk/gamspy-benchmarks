# Euclidean Steiner

Connect all given points in the plane with a network of straight lines that is as short as possible. The network may use new points, called *Steiner points*, where lines meet.

- **Example:** three roads that meet in the middle of a triangle are often shorter than two of its sides. For the corners of a square with side 1, two new points reduce the length from 3 to about 2.73.
- **Hard part:** the new points can be anywhere, and there are many ways to link the points.

## Formulation

The shortest network is a tree. With $`n`$ given points, it never needs more than $`n - 2`$ new points. So the model always uses $`n - 2`$ new points, and each has exactly three links. Each given point has one link, which leads to a new point.

This covers every possible solution, because a new point can be at the same place as another point. The link between them then has the length 0. For example, a given point with two links in the real network is a given point plus a new point at the same place.

**Sets**

- $`i \in I`$: given points
- $`s, t, u \in S = \{1, \dots, n - 2\}`$: new points
- $`c \in \{x, y\}`$: directions

**Parameters**

- $`p_{ic}`$: coordinates of given point $`i`$ (`spot` in the code)
- $`F_i`$: longest possible distance from given point $`i`$ to a new point (`farthest` in the code)
- $`G`$: longest possible distance between two new points (`diagonal` in the code)

All new points are inside the smallest rectangle around the given points. This gives $`F_i`$ and $`G`$.

**Variables**

- $`z_{sc}`$: coordinates of new point $`s`$, inside the rectangle (`place` in the code)
- $`y_{is} \in \{0, 1\}`$: 1 if given point $`i`$ is linked to new point $`s`$ (`attach` in the code)
- $`w_{st} \in \{0, 1\}`$ for $`s < t`$: 1 if new point $`t`$ is linked to the earlier new point $`s`$ (`link` in the code)
- $`a_i \ge 0`$: length of the link of given point $`i`$ (`reach` in the code)
- $`b_t \ge 0`$: length of the link from new point $`t`$ to an earlier one (`step` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{i} a_i + \sum_{t > 1} b_t \\
\text{s.t.}\quad & \sum_{s} y_{is} = 1 && i \in I \\
& \sum_{s < t} w_{st} = 1 && t > 1 \\
& \sum_{i} y_{is} + \sum_{t > s} w_{st} + \sum_{t < s} w_{ts} = 3 && s \in S \\
& \sqrt{\textstyle\sum_{c} (p_{ic} - z_{sc})^2} \le a_i + F_i (1 - y_{is}) && i \in I,\ s \in S \\
& \sqrt{\textstyle\sum_{c} (z_{sc} - z_{tc})^2} \le b_t + G (1 - w_{st}) && s < t \\
& y_{11} = 1 \\
& w_{st} \le \sum_{u \le s,\ u < t - 1} w_{u,t-1} && s < t,\ t > 2
\end{aligned}
```

- **Tree:** each new point but the first is linked to exactly one earlier new point. This makes the network connected without circles.
- **Lengths:** if a link exists, its length is at least the distance between its two points. Otherwise, the constraint has no effect.
- **Numbers:** the last two constraints only give the new points a fixed order. The first given point is linked to new point 1, and the other new points are numbered in the order of the points that they are linked to. Otherwise, the same network would appear many times with other numbers, and the solver would need much more time.

The two constraints with a square root are *second-order cones*. In the code, each has three more variables and three more constraints: one for each of the two parts of the distance, and one for the right side. The solver then recognizes the cones and can prove that a solution is optimal.

## Run it

```bash
uv run python or_library/euclidean_steiner/gamspy_model.py              # estein1-9, 7 points
uv run python or_library/euclidean_steiner/gamspy_model.py estein1-4    # 8 points
uv run python or_library/euclidean_steiner/gamspy_model.py estein10-1   # 10 points
```

The last number in a name is the number of the problem in its file. For example, `estein1-9` is problem 9 of the file `estein1`. All three problems fit the demo license.

The model names CPLEX as its solver. GAMSPy's default solver for this type of model, SBB, can't handle these cones reliably: it stops with a network that is too long, or without one.

## Data

There are 15 files with 242 problems. `estein1` has 46 problems with 3 to 62 points. The other files have 15 problems each with 10 to 1,000 points, and `estein10000` has one with 10,000 points.

## Results

OR-Library has the optimal values for up to 100 points.

| Problem | Points | Variables | Constraints | Length | Reference value | Type |
|---|---|---|---|---|---|---|
| `estein1-1` | 5 | 85 | 85 | 1.664399 | 1.664399 | Published |
| `estein1-9` | 7 | 201 | 206 | 1.559423 | 1.559423 | Published |
| `estein1-4` | 8 | 277 | 286 | 2.138789 | 2.138789 | Published |
| `estein10-1` | 10 | 465 | 485 | 2.020674 | 2.020674 | Published |

CPLEX solved all problems in this table to proven optimality.

`estein1-6` with 12 points is already too large for this model. It has 701 variables and 736 constraints. Within a time limit of 30 minutes, CPLEX found a network with a length of 2.237795. The lower bound was 0.964555, so a gap of 57% was left. The published optimal value is 2.184205.

This model shows how to write the problem in GAMSPy. The best way to solve large problems is a special method: [GeoSteiner](https://doi.org/10.1007/s12532-018-0135-8) solves problems with thousands of points.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/esteininfo.html), under the [MIT license](../DATA_LICENSE). The problems in `estein1` come from J. Soukup and W. F. Chow (1973).
- **Origin:** J. E. Beasley, ["A heuristic for Euclidean and rectilinear Steiner problems"](https://doi.org/10.1016/0377-2217(92)90214-T), *European Journal of Operational Research* 58(2) (1992), 284–292.
- **Formulation:** our own, based on M. Fampa and N. Maculan, ["Using a conic formulation for finding Steiner minimal trees"](https://doi.org/10.1023/B:NUMA.0000021765.17831.bc), *Numerical Algorithms* 35 (2004), 315–330.
