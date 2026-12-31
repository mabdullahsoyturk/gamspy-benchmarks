# Vehicle routing on a sparse feasibility graph

Vehicles visit customers and return to the depot. Each customer is visited once. Find routes for all customers, so that the vehicles drive as little as possible.

- **Roads:** only some pairs of customers can follow each other on a route. These pairs are the *feasibility graph*. It is *sparse*, because each customer has only a few possible neighbors.
- **Length:** each route has a largest length. A stop also counts for a certain length, the *drop allowance*, because it takes time. The allowances don't count for the total distance. Each customer has one stop, so their sum is the same for all solutions.
- **Vehicles:** there are enough vehicles, and each one can carry all goods. The files do have a load limit, but it is so large that it never matters.
- **Distances:** straight lines, not rounded.

## Formulation

The model doesn't decide in which direction a route is driven, because both directions have the same length.

**Sets**

- $`i, j \in I`$: places. Place 0 is the depot, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`R`$: roads, which are the pairs $`(i, j)`$ with $`i < j`$ that can follow each other (`road` in the code)

**Parameters**

- $`c_{ij}`$: distance between $`i`$ and $`j`$ (`distance` in the code)
- $`a_i > 0`$: allowance for a stop at customer $`i`$, and $`a_0 = 0`$ (`allowance` in the code)
- $`L`$: largest length of a route (`data.longest` in the code)

**Variables**

- $`x_{ij}`$: how often a vehicle drives between $`i`$ and $`j`$ (`drive` in the code). This is 0 or 1, but can be 2 for roads from the depot, because a route with one customer uses the same road twice.
- $`k \in \{0, 1, 2, \dots\}`$: number of routes (`routes` in the code)
- $`f_{ij}`$: flow of fuel from $`i`$ to $`j`$, in the middle of the road. It is negative if the fuel goes from $`j`$ to $`i`$ (`flow` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in R} c_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{j : (i,j) \in R} x_{ij} + \sum_{j : (j,i) \in R} x_{ji} = 2 && i \in C \\
& \sum_{j : (0,j) \in R} x_{0j} = 2 k \\
& \sum_{j : (j,i) \in R} f_{ji} - \sum_{j : (i,j) \in R} f_{ij} = 2 a_i + \sum_{j : (i,j) \in R} c_{ij} x_{ij} + \sum_{j : (j,i) \in R} c_{ji} x_{ji} && i \in C \\
& f_{ij} \le \left(L - 2 (c_{0i} + a_i) - c_{ij}\right) x_{ij} && (i,j) \in R \\
& -f_{ij} \le \left(L - 2 (c_{0j} + a_j) - c_{ij}\right) x_{ij} && (i,j) \in R
\end{aligned}
```

The first constraint says that a vehicle comes to each customer and leaves. The second counts the routes. This follows from the first one, but it helps the solver.

The others limit the length of the routes. Imagine that fuel flows from the depot into *both* ends of a route, at most $`L`$ into each end. Everything on the route uses twice as much fuel as its length: a stop uses $`2 a_i`$ and a road uses $`2 c_{ij}`$. Then twice the length of the route is at most $`2L`$, so the length is at most $`L`$. The last two constraints make sure that fuel only flows on roads that a vehicle drives. So a circle that doesn't pass the depot gets no fuel, and isn't possible.

In the model, each customer uses the fuel for its stop and for the nearest half of its roads. So the flow is measured in the middle of each road. The last two constraints also limit the flow in both directions. The fuel in the middle of the road from $`i`$ to $`j`$ has already been used for the way from the depot to $`i`$, the stop at $`i`$, and half of the road. The way to $`i`$ is at least as long as the straight line $`c_{0i}`$. The idea comes from a model with two flows for vehicles with a limited load [1].

## Run it

```bash
uv run python or_library/vehicle_routing_on_a_sparse_feasibility_graph/gamspy_model.py             # vrpfeas1
uv run python or_library/vehicle_routing_on_a_sparse_feasibility_graph/gamspy_model.py vrpfeas2    # takes a lot of time
```

All problems except `vrpfeas8` fit the demo license.

[instances.csv](instances.csv) lists eight problems, `vrpfeas1` to `vrpfeas8`, with 50 to 856 customers.

## Results

OR-Library lists no reference values. CPLEX, GAMSPy's default solver for this model, solved this problem to proven optimality.

| Problem | Customers | Roads | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `vrpfeas1` | 50 | 187 | 375 | 475 | 555.43 | 555.43 | Proven |

A larger problem, `vrpfeas2` with 75 customers and 287 roads, has 575 variables and 725 constraints. CPLEX found routes with a total distance of 908.70 within a time limit of 30 minutes. The lower bound was 883.61, so a gap of 2.8% was left.

## Source

- **Instances:** [OR-Library, vehicle routing with a sparse feasibility graph](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrpfeasinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** J. E. Beasley and N. Christofides, ["Vehicle routing with a sparse feasibility graph"](https://doi.org/10.1016/S0377-2217(96)00048-3), *European Journal of Operational Research* 98(3) (1997), 499–511.
- **Formulation:** our own, based on [1].

References:

1. R. Baldacci, E. Hadjiconstantinou and A. Mingozzi, ["An Exact Algorithm for the Capacitated Vehicle Routing Problem Based on a Two-Commodity Network Flow Formulation"](https://doi.org/10.1287/opre.1040.0111), *Operations Research* 52(5) (2004), 723–738.
