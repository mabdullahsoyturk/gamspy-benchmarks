# Capacitated vehicle routing

Vehicles bring goods from a depot to customers. Find the routes with the shortest total distance.

- **Routes:** each route starts and ends at the depot, and each customer gets all its goods from one vehicle.
- **Capacity:** all vehicles are the same, and each one can only carry a limited load.
- **Time:** in some problems, the time of a route is limited too. A distance of 1 takes a time of 1, and each customer takes a *drop time*.

The problem is in two libraries. TSPLIB has problems without a time limit, and OR-Library has both kinds.

## Formulation

The model doesn't decide in which direction a route is driven, because both directions have the same length.

**Sets**

- $`i, j \in I`$: places. Place 0 is the depot, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`R`$: roads, which are pairs $`(i, j)`$ with $`i < j`$ whose demands fit in one vehicle together (`road` in the code)

**Parameters**

- $`q_i > 0`$: demand of customer $`i`$, and $`q_0 = 0`$ (`demand` in the code)
- $`c_{ij}`$: distance between $`i`$ and $`j`$, with $`c_{00} = 0`$ (`distance` in the code)
- $`Q`$: capacity of a vehicle (`capacity` in the code)
- $`V`$: largest number of routes (`data.vehicles` in the code). If any number is allowed, it's the number of customers.
- $`T`$: longest time of a route (`max_time` in the code)
- $`s_i`$: drop time at customer $`i`$, and $`s_0 = 0`$ (`drop` in the code)

**Variables**

- $`x_{ij}`$: how often a vehicle drives between $`i`$ and $`j`$ (`drive` in the code). This is 0 or 1, but can be 2 for roads from the depot, because a route with one customer uses the same road twice.
- $`k`$: number of routes, an integer with $`\lceil \sum_i q_i / Q \rceil \le k \le V`$ (`routes` in the code)
- $`f_{ij}`$: flow of goods from $`i`$ to $`j`$. It is negative if the goods go from $`j`$ to $`i`$ (`goods` in the code)
- $`g_{ij}`$: flow of time from $`i`$ to $`j`$, in the same way (`time` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in R} c_{ij} x_{ij} \\
\text{s.t.}\quad & \sum_{j : (i,j) \in R} x_{ij} + \sum_{j : (j,i) \in R} x_{ji} = 2 && i \in C \\
& \sum_{j : (0,j) \in R} x_{0j} = 2 k \\
& \sum_{j : (j,i) \in R} f_{ji} - \sum_{j : (i,j) \in R} f_{ij} = 2 q_i && i \in C \\
& f_{ij} \le (Q - 2 q_i)\, x_{ij} && (i,j) \in R \\
& -f_{ij} \le (Q - 2 q_j)\, x_{ij} && (i,j) \in R
\end{aligned}
```

**Capacity:** imagine that goods flow from the depot into *both* ends of a route, at most $`Q`$ into each end, and that each customer takes twice its demand. Then twice the demand on the route is at most $`2Q`$, so the demand is at most $`Q`$. The last two constraints make sure that goods only flow on roads that a vehicle drives. So a circle that doesn't pass the depot gets no goods, and isn't possible. The idea comes from a model with two flows [1]. It's the same as in [period vehicle routing](../../or_library/period_vehicle_routing/README.md).

If the time of a route is limited, there are three more constraints:

```math
\begin{aligned}
& \sum_{j : (j,i) \in R} \left(g_{ji} - c_{ji} x_{ji}\right) - \sum_{j : (i,j) \in R} \left(g_{ij} + c_{ij} x_{ij}\right) = 2 s_i && i \in C \\
& g_{ij} \le (T - 2 c_{0i} - 2 s_i - c_{ij})\, x_{ij} && (i,j) \in R \\
& -g_{ij} \le (T - 2 c_{0j} - 2 s_j - c_{ij})\, x_{ij} && (i,j) \in R
\end{aligned}
```

**Time:** here, time flows from the depot into both ends of a route, at most $`T`$ into each end. Both places at a road take its time, so each road is counted twice, and each customer takes twice its drop time. So twice the time of the route is at most $`2T`$.

- For a road from the depot, the second constraint is $`g_{0j} \le (T - c_{0j})\, x_{0j}`$: the depot has already taken the time of this road once.
- When the flow leaves customer $`i`$, all roads from the depot to $`i`$ were already taken twice. Together, they are at least as long as the direct way, $`c_{0i}`$.

## Run it

```bash
uv run python tsplib/capacitated_vehicle_routing/gamspy_model.py           # example, 10 customers
uv run python tsplib/capacitated_vehicle_routing/gamspy_model.py eil22     # 21 customers
uv run python tsplib/capacitated_vehicle_routing/gamspy_model.py vrpnc6    # 50 customers and limited route times: runs for more than 30 minutes, needs a full license
```

`example` and the TSPLIB problems with up to 33 places fit the demo license, although `eil30` takes much longer than the others. The number in the names of TSPLIB includes the depot. [example](data/example.vrp) is a small problem that we made up.

## Data

| Problems | Library | Customers | Distances | Number of vehicles |
|---|---|---|---|---|
| `eil7` to `eilB101`, `att48` | TSPLIB | 6 to 100 | whole numbers | the fewest that can carry all goods |
| `vrpnc1` to `vrpnc14` | OR-Library | 50 to 199 | straight lines, not rounded | any number |

- **Number of vehicles:** the files don't have it. The two rules in the table are the ones of the published values [2].
- **Time limit:** `vrpnc6` to `vrpnc10`, `vrpnc13` and `vrpnc14` have one.
- **Same problems:** OR-Library also has `vrp1` to `vrp10`, but these files don't have the capacity. They have the same customers as `eil7`, `eil13`, `eil22`, `eil23`, `eil30`, `eil31`, `eil33`, `eil51`, and the problems with 76 and 101 places. Only one distance in `vrp6` is different.
- **Not included:** `gil262` from TSPLIB. It lists 13 possible depots and doesn't say which ones to use.

[instances.csv](instances.csv) lists all 29 problems, which the code downloads when they are first used.

## Results

CPLEX, GAMSPy's default solver for this model, solved the problems in this table to proven optimality.

| Problem | Customers | Routes | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `example` | 10 | 4 | 111 | 131 | 369 | 369 | Proven |
| `eil7` | 6 | 2 | 43 | 55 | 114 | 114 | Proven |
| `eil13` | 12 | 4 | 157 | 181 | 290 | 290 | Proven |
| `eil22` | 21 | 4 | 463 | 505 | 375 | 375 [2] | Published |
| `eil23` | 22 | 3 | 497 | 541 | 569 | 569 [2] | Published |
| `eil31` | 30 | 7 | 891 | 951 | 379 | 379 [2] | Published |
| `eil33` | 32 | 4 | 1,057 | 1,121 | 835 | 835 [2] | Published |
| `att48` | 47 | 4 | 2,257 | 2,351 | 12,674 | 12,674 | Proven |
| `eil51` | 50 | 5 | 2,551 | 2,651 | 521 | 521 [2] | Published |
| `vrpnc1` | 50 | 5 | 2,551 | 2,651 | 524.61 | 524.61 [2] | Published |

For `example`, the tests get the same distance with a separate method that tries all routes. `vrpnc1` has the same places as `eil51`, but its distances are not rounded.

A larger problem, `vrpnc6`, has the same 50 customers as `vrpnc1` and also a time limit for each route. It has 3,826 variables and 5,251 constraints. Within a time limit of 30 minutes, CPLEX found 6 routes with a distance of 555.43, which is also the best known one [2], and the lower bound was 555.28. So a gap of 0.03% was left.

**Mixed-up distances:** `eil13` and `eil31` have a table with one half of the distances, because each pair of places is there only once. The numbers can be written row by row or column by column, and the header of the file says which one it is. OR-Library has the same tables with a number for each row, in `vrp2` and `vrp6`. They show that both tables are really written by column.

- **`eil13`:** the header is right, and the optimum is 290. The published value is 247 [2]. We get exactly this value if we read the numbers by row, so it belongs to a mixed-up table. The problem comes from the first paper on vehicle routing [3], and [a page about this paper](https://collignon.github.io/writing/dantzig) also names 290 as the best distance.
- **`eil31`:** the header says that the numbers are written by row, which is wrong. The published value of 379 [2] belongs to this mixed-up table. We follow the header, so that the value can be compared. With the distances of `vrp6`, the optimum is 1,205.

## Source

- **Instances from TSPLIB:** [TSPLIB](http://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/), G. Reinelt, ["TSPLIB—A Traveling Salesman Problem Library"](https://doi.org/10.1287/ijoc.3.4.376), *ORSA Journal on Computing* 3 (1991), 376–384. They are downloaded from [a copy on GitHub](https://github.com/pdrozdowski/TSPLib.Net), because the official site was unreachable in December 2026. TSPLIB doesn't state a license.
- **Instances from OR-Library:** [OR-Library, single-period vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrpinfo.html), under the [MIT license](../../or_library/DATA_LICENSE). They come from N. Christofides, A. Mingozzi and P. Toth, "The vehicle routing problem", in *Combinatorial Optimization*, Wiley (1979).
- **Formulation:** our own, based on [1].

References:

1. R. Baldacci, E. Hadjiconstantinou and A. Mingozzi, ["An Exact Algorithm for the Capacitated Vehicle Routing Problem Based on a Two-Commodity Network Flow Formulation"](https://doi.org/10.1287/opre.1040.0111), *Operations Research* 52(5) (2004), 723–738.
2. E. Uchoa, D. Pecin, A. Pessoa, M. Poggi, T. Vidal and A. Subramanian, ["New benchmark instances for the Capacitated Vehicle Routing Problem"](https://doi.org/10.1016/j.ejor.2016.08.012), *European Journal of Operational Research* 257(3) (2017), 845–858, with a [free preprint](https://optimization-online.org/wp-content/uploads/2014/10/4597.pdf). The values are in Table 1 and Table 7 of the preprint.
3. G. B. Dantzig and J. H. Ramser, ["The Truck Dispatching Problem"](https://doi.org/10.1287/mnsc.6.1.80), *Management Science* 6(1) (1959), 80–91.
