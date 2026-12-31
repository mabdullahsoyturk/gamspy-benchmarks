# Fixed areas

Vehicles bring goods from a depot to customers. The customers are divided into areas, and each area has one vehicle that always serves it. The areas are fixed, but each day the vehicle only visits the customers of its area that need something on that day. Divide the customers so that the vehicles drive as little as possible on average.

- **Areas:** each customer is in one area. This way, drivers and customers get to know each other, although the tours change from day to day.
- **Demand:** the demand of each customer is known for each day. On some days it is zero, and then the vehicle doesn't stop there.
- **Vehicles:** they all have the same capacity. A vehicle must be able to carry the whole demand of its area on each day.
- **Distances:** straight lines, not rounded.

The paper with this problem isn't freely available, and [its abstract](https://people.brunel.ac.uk/~mastjjb/jeb/abstracts/omega84a.html) only describes the problem in words. So some details here are our own reading, see [Data](#data).

## Formulation

The model doesn't decide in which direction a tour is driven, because both directions have the same length.

**Sets**

- $`i, j \in I`$: places. Place 0 is the depot, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`d \in D`$: days, and $`C_d \subseteq C`$: customers with a demand on day $`d`$ (`active` in the code)
- $`a \in A`$: areas. Areas can be empty, so their number is a limit. The best solution can use fewer.
- $`R_d`$: roads on day $`d`$, which are the pairs $`(i, j)`$ with $`i < j`$, $`i \in C_d \cup \{0\}`$ and $`j \in C_d`$ whose demands fit into a vehicle together (`road` in the code)

**Parameters**

- $`c_{ij}`$: distance between $`i`$ and $`j`$ (`distance` in the code)
- $`q_{id}`$: demand of customer $`i`$ on day $`d`$, and $`q_{0d} = 0`$ (`demand` in the code)
- $`Q`$: capacity of a vehicle (`data.capacity` in the code)

**Variables**

- $`y_{ia} \in \{0, 1\}`$: 1 if customer $`i`$ is in area $`a`$ (`assign` in the code)
- $`x_{ijd}`$: how often a vehicle drives between $`i`$ and $`j`$ on day $`d`$ (`drive` in the code). This is 0 or 1, but can be 2 for roads from the depot, because a tour with one customer uses the same road twice.
- $`k_d \in \{0, 1, 2, \dots\}`$: number of tours on day $`d`$ (`tours` in the code)
- $`f_{ijd}`$: flow of goods from $`i`$ to $`j`$ on day $`d`$. It is negative if the goods go from $`j`$ to $`i`$ (`flow` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \frac{1}{|D|} \sum_{d \in D} \sum_{(i,j) \in R_d} c_{ij} x_{ijd} \\
\text{s.t.}\quad & \sum_{a \in A} y_{ia} = 1 && i \in C \\
& \sum_{i \in C_d} q_{id} y_{ia} \le Q && a \in A,\ d \in D \\
& x_{ijd} + y_{ia} - y_{ja} \le 1 && d \in D,\ (i,j) \in R_d,\ i \in C,\ a \in A \\
& \sum_{j : (i,j) \in R_d} x_{ijd} + \sum_{j : (j,i) \in R_d} x_{jid} = 2 && d \in D,\ i \in C_d \\
& \sum_{j : (0,j) \in R_d} x_{0jd} = 2 k_d && d \in D \\
& \sum_{j : (j,i) \in R_d} f_{jid} - \sum_{j : (i,j) \in R_d} f_{ijd} = 2 q_{id} && d \in D,\ i \in C_d \\
& f_{ijd} \le (Q - 2 q_{id})\, x_{ijd} && d \in D,\ (i,j) \in R_d \\
& -f_{ijd} \le (Q - 2 q_{jd})\, x_{ijd} && d \in D,\ (i,j) \in R_d
\end{aligned}
```

- **Areas:** each customer is in one area, and one vehicle can carry the demand of an area on each day. If a vehicle drives from $`i`$ to $`j`$, the third constraint says that $`j`$ is in the area of $`i`$. One direction is enough, because each customer has only one area.
- **Tours:** on each day, a vehicle comes to each customer with a demand and leaves. The next constraint counts the tours. This follows from the previous one, but it helps the solver.
- **No circles without the depot:** imagine that goods flow from the depot into *both* ends of a tour, at most $`Q`$ into each end, and that each customer takes twice the demand. The last two constraints make sure that goods only flow on roads that a vehicle drives. So a circle that doesn't pass the depot gets no goods, and isn't possible. This idea comes from [1].

The model doesn't forbid two tours in the same area on one day. But one tour through all these customers is never longer than two, and it fits into the vehicle. So there is always a best solution with one tour in each area.

The areas are interchangeable, so the same solution could appear many times with other numbers for the areas. To avoid this, the code only allows area 1 for customer 1, areas 1 and 2 for customer 2, and so on.

## Run it

```bash
uv run python or_library/fixed_areas/gamspy_model.py                # area1-25-5
uv run python or_library/fixed_areas/gamspy_model.py area1-30-5     # area1 with 30 customers and 5 days
uv run python or_library/fixed_areas/gamspy_model.py area1          # takes a lot of time
```

`area1-25-5` has only the first 25 customers and the first 5 days of `area1`. It fits the demo license, but the others don't.

## Data

OR-Library has six files, `area1` to `area6`, with 50, 75 or 100 customers and 100 days. They only have the demands. The coordinates and the capacity come from the vehicle routing problems on which they are based, `vrpnc1` to `vrpnc3`.

- **Capacity:** each demand is zero, or between 90 and 110 times the demand in the base. So we also multiply the capacity by 100. No source says this, but the problems make no sense without it.
- **Number of vehicles:** the files don't give it. We allow one vehicle more than the least number that can carry the demand of the busiest day.
- **24 problems:** the paper has 24 problems, with three to five for each file. We couldn't find out what the differences are, so we only have one for each file.

## Results

We found no published values. CPLEX, GAMSPy's default solver for this model, solved this problem to proven optimality.

| Problem | Customers | Days | Vehicle limit | Variables | Constraints | Average distance | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `area1-25-5` | 25 | 5 | 3 | 670 | 1,469 | 195.12 | 195.12 | Proven |

The complete `area1` with 50 customers, 100 days and at most 4 areas is much too large for this model. It has 43,332 variables and 125,654 constraints. CPLEX found a solution with an average distance of 967.88 within a time limit of 30 minutes. The lower bound was 286.10, so a gap of 70% was left. This solution is poor, because each of its tours visits only one customer.

With all 50 customers but only the first 5 days (`area1-50-5`), the model has 2,185 variables and 5,823 constraints. After 10 minutes, the best solution had an average distance of 327.89, with a lower bound of 301.91 and a gap of 8%.

## Source

- **Instances:** [OR-Library, fixed areas](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/areainfo.html) and [vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrpinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** K. F. Wong and J. E. Beasley, ["Vehicle routing using fixed delivery areas"](https://doi.org/10.1016/0305-0483(84)90062-8), *Omega* 12(6) (1984), 591–600.
- **Formulation:** our own, based on [1].

References:

1. R. Baldacci, E. Hadjiconstantinou and A. Mingozzi, ["An Exact Algorithm for the Capacitated Vehicle Routing Problem Based on a Two-Commodity Network Flow Formulation"](https://doi.org/10.1287/opre.1040.0111), *Operations Research* 52(5) (2004), 723–738.
