# Period vehicle routing

Vehicles bring goods from a depot to customers over several days. Each customer needs a certain number of visits, and has a list of *plans* to choose from. A plan is a set of days, such as Monday and Thursday. Each visit brings the same amount. Choose a plan for each customer and the routes for each day, so that the vehicles drive as little as possible.

- **Routes:** each route starts and ends at the depot. Each customer gets all its goods for a day from one vehicle.
- **Vehicles:** all vehicles are the same. Each one drives at most one route a day, and can only carry a limited load.
- **Distances:** straight lines, not rounded.

## Formulation

The model doesn't decide in which direction a route is driven, because both directions have the same length.

**Sets**

- $`i, j \in I`$: places. Place 0 is the depot, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`d \in D`$: days
- $`p \in P`$: plans, and $`P_i \subseteq P`$: plans that customer $`i`$ can have (`allowed` in the code)
- $`P_{id} \subseteq P_i`$: those with a visit on day $`d`$ (`visit_day` in the code)
- $`R`$: roads, which are pairs $`(i, j)`$ with $`i < j`$ whose demands fit in one vehicle together (`road` in the code)

**Parameters**

- $`q_i > 0`$: demand of customer $`i`$ on each visit, and $`q_0 = 0`$ (`demand` in the code)
- $`c_{ij}`$: distance between $`i`$ and $`j`$ (`distance` in the code)
- $`Q`$: capacity of a vehicle (`capacity` in the code)
- $`V`$: number of vehicles (`data.vehicles` in the code)

**Variables**

- $`y_{ip} \in \{0, 1\}`$: 1 if customer $`i`$ gets plan $`p`$ (`choose` in the code)
- $`x_{ijd}`$: how often a vehicle drives between $`i`$ and $`j`$ on day $`d`$ (`drive` in the code). This is 0 or 1, but can be 2 for roads from the depot, because a route with one customer uses the same road twice.
- $`k_d \in \{0, \dots, V\}`$: number of routes on day $`d`$ (`routes` in the code)
- $`f_{ijd}`$: flow of goods from $`i`$ to $`j`$ on day $`d`$. It is negative if the goods go from $`j`$ to $`i`$ (`flow` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in R} \sum_{d \in D} c_{ij} x_{ijd} \\
\text{s.t.}\quad & \sum_{p \in P_i} y_{ip} = 1 && i \in C \\
& \sum_{j : (i,j) \in R} x_{ijd} + \sum_{j : (j,i) \in R} x_{jid} = 2 \sum_{p \in P_{id}} y_{ip} && i \in C,\ d \in D \\
& \sum_{j : (0,j) \in R} x_{0jd} = 2 k_d && d \in D \\
& \sum_{j : (j,i) \in R} f_{jid} - \sum_{j : (i,j) \in R} f_{ijd} = 2 q_i \sum_{p \in P_{id}} y_{ip} && i \in C,\ d \in D \\
& f_{ijd} \le (Q - 2 q_i)\, x_{ijd} && (i,j) \in R,\ d \in D \\
& -f_{ijd} \le (Q - 2 q_j)\, x_{ijd} && (i,j) \in R,\ d \in D
\end{aligned}
```

The first three constraints give each customer a plan, and make sure that a vehicle comes and goes on each day of the plan.

The others limit the load. Imagine that goods flow from the depot into *both* ends of a route, at most $`Q`$ into each end, and that each customer takes twice its demand. Then twice the demand on the route is at most $`2Q`$, so the demand is at most $`Q`$. The last two constraints make sure that goods only flow on roads that a vehicle drives. So a circle that doesn't pass the depot gets no goods, and isn't possible. The idea comes from a model with two flows [1].

They also use that a customer has already taken its goods when the flow leaves it. This doesn't change which routes are possible, but it helps the solver.

**Fixed plan**

In many problems, all days can be shifted: the routes of day 1 move to day 2, and so on, and those of the last day move to day 1. This gives a solution with the same length. To leave out such copies, the model fixes the plan of one customer, if the plans of all customers allow this. `find_fixed_plan` in [data_loader.py](data_loader.py) checks it.

## Run it

```bash
uv run python or_library/period_vehicle_routing/gamspy_model.py        # example
uv run python or_library/period_vehicle_routing/gamspy_model.py p14    # takes a few minutes
```

Both fit the demo license. [example](data/example) is a small problem that we made up.

[instances.csv](instances.csv) lists 32 published problems, `p01` to `p32`, with 20 to 417 customers and 2 to 10 days. OR-Library has four files for this problem, but doesn't describe their format. It links to the files that we use. The code downloads them when they are first used.

## Results

CPLEX, GAMSPy's default solver for this model, solved both problems in this table to proven optimality.

| Problem | Customers | Days | Vehicles | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `example` | 8 | 4 | 2 | 307 | 356 | 453.42 | 453.42 | Proven |
| `p14` | 20 | 4 | 2 | 1,736 | 1,864 | 954.81 | 954.81 [2, Table 3.2] | Published |

For `example`, the tests get the same distance with a separate method that tries all plans.

A larger problem, `p15` with 38 customers, 4 days and 2 vehicles, has 6,034 variables and 6,274 constraints. CPLEX found routes with a total distance of 1,862.63 within a time limit of 30 minutes. This equals the published optimum [2, Table 3.2], but the lower bound was 1,827.16. So a gap of 1.9% was left.

## Source

- **Instances:** [collection of J.-F. Cordeau](http://neumann.hec.ca/chairedistributique/data/pvrp/old/), linked from [OR-Library, period routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/periodinfo.html). The [format](http://neumann.hec.ca/chairedistributique/data/README.TXT) is described there. The collection doesn't state a license.
- **Origin:** N. Christofides and J. E. Beasley, ["The period routing problem"](https://doi.org/10.1002/net.3230140205), *Networks* 14(2) (1984), 237–256. Some of the problems come from later papers, such as I. M. Chao, B. L. Golden and E. Wasil, ["An improved heuristic for the period vehicle routing problem"](https://doi.org/10.1002/net.3230260104), *Networks* 26(1) (1995), 25–44.
- **Formulation:** our own, based on [1].

References:

1. R. Baldacci, E. Hadjiconstantinou and A. Mingozzi, ["An Exact Algorithm for the Capacitated Vehicle Routing Problem Based on a Two-Commodity Network Flow Formulation"](https://doi.org/10.1287/opre.1040.0111), *Operations Research* 52(5) (2004), 723–738.
2. E. Bartolini, ["Algorithms for network design and routing problems"](https://amsdottorato.unibo.it/id/eprint/2107/), PhD thesis, University of Bologna (2009).
