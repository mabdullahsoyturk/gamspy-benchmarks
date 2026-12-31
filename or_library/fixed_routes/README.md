# Fixed routes

Vehicles bring goods from a depot to customers. They drive the *same* routes each day, although the demand of the customers changes from day to day. Find routes that are as short as possible, and on which no vehicle has too much to carry on any day.

- **Fixed:** each customer is always on the same route, and each route always has the same order. This is easier for drivers and customers than new routes each day.
- **Demand:** the demand of each customer is known for each day. Each customer needs a delivery on each day.
- **Vehicles:** they all have the same capacity. There are enough of them, so the number of routes is free. This is our own reading: [1] also mentions the goal to use as few vehicles as possible first.
- **Distance:** it is the same on each day, so we only count it once.

This is a vehicle routing problem in which each route has to fit on several days.

The paper with this problem isn't freely available, so we use the description in [1, section 2.3]. There, a company can also accept that a route is too full on some days. We require that all routes fit on all days.

## Formulation

The model doesn't decide in which direction a route is driven, because both directions have the same length.

**Sets**

- $`i, j \in I`$: places. Place 0 is the depot, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`d \in D`$: days
- $`R`$: roads, which are the pairs $`(i, j)`$ with $`i < j`$ whose demands fit into a vehicle together on each day (`road` in the code)

**Parameters**

- $`c_{ij}`$: distance between $`i`$ and $`j`$ (`distance` in the code)
- $`q_{id} > 0`$: demand of customer $`i`$ on day $`d`$, and $`q_{0d} = 0`$ (`demand` in the code)
- $`Q`$: capacity of a vehicle (`data.capacity` in the code)

**Variables**

- $`x_{ij}`$: how often a vehicle drives between $`i`$ and $`j`$ on each day (`drive` in the code). This is 0 or 1, but can be 2 for roads from the depot, because a route with one customer uses the same road twice.
- $`k \in \{0, 1, 2, \dots\}`$: number of routes (`routes` in the code)
- $`f_{ijd}`$: flow of goods from $`i`$ to $`j`$ on day $`d`$. It is negative if the goods go from $`j`$ to $`i`$ (`flow` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in R} c_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{j : (i,j) \in R} x_{ij} + \sum_{j : (j,i) \in R} x_{ji} = 2 && i \in C \\
& \sum_{j : (0,j) \in R} x_{0j} = 2 k \\
& \sum_{j : (j,i) \in R} f_{jid} - \sum_{j : (i,j) \in R} f_{ijd} = 2 q_{id} && i \in C,\ d \in D \\
& f_{ijd} \le (Q - 2 q_{id})\, x_{ij} && (i,j) \in R,\ d \in D \\
& -f_{ijd} \le (Q - 2 q_{jd})\, x_{ij} && (i,j) \in R,\ d \in D
\end{aligned}
```

The first constraint says that a vehicle comes to each customer and leaves. The second counts the routes. This follows from the first one, but it helps the solver.

The others make sure that each route fits on each day. Imagine that goods flow from the depot into *both* ends of a route, at most $`Q`$ into each end, and that each customer takes twice the demand. Then twice the demand on the route is at most $`2Q`$, so the demand is at most $`Q`$. The last two constraints make sure that goods only flow on roads that a vehicle drives. So a circle that doesn't pass the depot gets no goods, and isn't possible. They also use that a customer takes $`2 q_{id}`$ from the flow before it goes on. This idea comes from [2]. The roads $`x_{ij}`$ are the same for all days, but each day has its own flow.

## Run it

```bash
uv run python or_library/fixed_routes/gamspy_model.py           # fixed2
uv run python or_library/fixed_routes/gamspy_model.py fixed1
```

Both fit the demo license.

## Data

OR-Library has ten problems, `fixed1` to `fixed10`. The files only have the demands. The rest comes from the vehicle routing problems on which they are based:

| Problem | Customers | Distances | Capacity in the base |
|---|---|---|---|
| `fixed1` | 6 | table in `vrp1` | 3, from [eil7](https://github.com/pdrozdowski/TSPLib.Net/blob/5cb1449963fa56176c062ff806eb831dcbc07c54/TSPLIB95/vrp/eil7.vrp) |
| `fixed2` | 12 | table in `vrp2` | 6,000, from [E-n13-k4](https://github.com/vidalt/CVRPLIB/blob/master/E/Instances/E-n13-k4.vrp) |
| `fixed6` | 30 | table in `vrp6` | 140, from [E-n31-k7](https://github.com/vidalt/CVRPLIB/blob/master/E/Instances/E-n31-k7.vrp) |
| `fixed8` | 50 | coordinates in `vrpnc1` | 160 |
| `fixed9` | 75 | coordinates in `vrpnc2` | 140 |
| `fixed10` | 100 | coordinates in `vrpnc3` | 200 |

- **Capacity:** each demand is between 90 and 110 times the demand in the base. So we also multiply the capacity by 100. No source says this, but the problems make no sense without it.
- **Distances:** the tables have whole numbers. With coordinates, distances are straight lines, not rounded.
- **Left out:** `fixed3`, `fixed4`, `fixed5` and `fixed7` are based on problems that also limit the length of a route. We couldn't find out if and how this limit applies here.

## Results

We found no published values. CPLEX, GAMSPy's default solver for this model, solved both problems in this table to proven optimality.

| Problem | Customers | Days | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `fixed1` | 6 | 5 | 127 | 247 | 132 | 132 | Proven |
| `fixed2` | 12 | 5 | 469 | 853 | 290 | 290 | Proven |

For `fixed1`, the tests get the same distance with a separate method that tries all routes.

A larger problem, `fixed6` with 30 customers, has 2,581 variables and 4,481 constraints. CPLEX found routes with a total distance of 1,253 within a time limit of 30 minutes. The lower bound was 1,219.24, so a gap of 2.7% was left.

## Source

- **Instances:** [OR-Library, fixed routes](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/fixedinfo.html) and [vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrpinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley, ["Fixed Routes"](https://doi.org/10.1057/jors.1984.5), *Journal of the Operational Research Society* 35(1) (1984), 49–55. There is also an [erratum](https://doi.org/10.1057/jors.1984.59), but we couldn't read it.
- **Formulation:** our own, based on [2].

References:

1. A. L. Rademeyer, ["The assignment routing problem with nominated delivery days (ARPNDD): definition and solution heuristics"](http://hdl.handle.net/10539/5832), MSc dissertation, University of the Witwatersrand (2008).
2. R. Baldacci, E. Hadjiconstantinou and A. Mingozzi, ["An Exact Algorithm for the Capacitated Vehicle Routing Problem Based on a Two-Commodity Network Flow Formulation"](https://doi.org/10.1287/opre.1040.0111), *Operations Research* 52(5) (2004), 723–738.
