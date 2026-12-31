# Site-dependent multi-trip period routing

Vehicles bring goods from a depot to customers over several days. Each customer needs a certain number of visits, and has a list of *plans* to choose from. A plan is a set of days. Choose a plan for each customer, the vehicle for each visit, and the trips of each vehicle, so that the total cost is as low as possible.

This is [period vehicle routing](../period_vehicle_routing/README.md) with three differences:

- **Site-dependent:** the vehicles are different. Some vehicles can't visit some customers, for example because they are too big for a narrow street.
- **Multi-trip:** a vehicle can make several trips on one day. It returns to the depot to load after each trip.
- **Limited time:** the time that a vehicle needs on one day is limited. This includes the time to drive, to load at the depot, and to unload at the customers. The limit holds for all trips of the day together, as in the paper. The description of the file format calls it the duration of a route.

The cost of a trip is its length, multiplied by the cost of the vehicle for each unit of distance. Distances are straight lines, not rounded.

## Formulation

The model doesn't decide in which direction a trip is driven, because both directions have the same length.

**Sets**

- $`i, j \in I`$: places. Place 0 is the depot, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`v \in V`$: vehicles, and $`V_i \subseteq V`$: vehicles that can visit customer $`i`$ (`access` in the code)
- $`d \in D`$: days
- $`p \in P`$: plans, and $`P_i \subseteq P`$: plans that customer $`i`$ can have (`allowed` in the code)
- $`P_{id} \subseteq P_i`$: those with a visit on day $`d`$ (`visit_day` in the code)
- $`R_v`$: roads for vehicle $`v`$, which are pairs $`(i, j)`$ with $`i < j`$. The vehicle can visit both places, and their demands fit in it together (`road` in the code)

**Parameters**

- $`q_i > 0`$: demand of customer $`i`$ on each visit, and $`q_0 = 0`$ (`demand` in the code)
- $`l_{ij}`$: distance between $`i`$ and $`j`$ (`distance` in the code)
- $`Q_v`$: capacity of vehicle $`v`$ (`capacity` in the code)
- $`T_v`$: longest time that vehicle $`v`$ can be used on a day (`longest_day` in the code)
- $`c_v`$: cost of vehicle $`v`$ for each unit of distance (`cost` in the code)
- $`a`$: time to drive one unit of distance (`data.travel_time` in the code)
- $`u_i`$: time to load one unit of goods at the depot and unload it at customer $`i`$ (`data.load_time + unload_time` in the code)

**Variables**

- $`y_{ip} \in \{0, 1\}`$: 1 if customer $`i`$ gets plan $`p`$ (`choose` in the code)
- $`z_{ivd} \in \{0, 1\}`$: 1 if vehicle $`v`$ visits customer $`i`$ on day $`d`$ (`visit` in the code)
- $`x_{ijvd}`$: how often vehicle $`v`$ drives between $`i`$ and $`j`$ on day $`d`$ (`drive` in the code). This is 0 or 1, but can be 2 for roads from the depot, because a trip to one customer uses the same road twice.
- $`k_{vd} \in \{0, 1, 2, \dots\}`$: number of trips of vehicle $`v`$ on day $`d`$ (`trips` in the code)
- $`f_{ijvd}`$: flow of goods from $`i`$ to $`j`$ in vehicle $`v`$ on day $`d`$. It is negative if the goods go from $`j`$ to $`i`$ (`flow` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{v \in V} \sum_{(i,j) \in R_v} \sum_{d \in D} c_v l_{ij} x_{ijvd} \\
\text{s.t.}\quad & \sum_{p \in P_i} y_{ip} = 1 && i \in C \\
& \sum_{v \in V_i} z_{ivd} = \sum_{p \in P_{id}} y_{ip} && i \in C,\ d \in D \\
& \sum_{j : (i,j) \in R_v} x_{ijvd} + \sum_{j : (j,i) \in R_v} x_{jivd} = 2 z_{ivd} && i \in C,\ v \in V_i,\ d \in D \\
& \sum_{j : (0,j) \in R_v} x_{0jvd} = 2 k_{vd} && v \in V,\ d \in D \\
& a \sum_{(i,j) \in R_v} l_{ij} x_{ijvd} + \sum_{i \in C : v \in V_i} u_i q_i z_{ivd} \le T_v && v \in V,\ d \in D \\
& \sum_{j : (j,i) \in R_v} f_{jivd} - \sum_{j : (i,j) \in R_v} f_{ijvd} = 2 q_i z_{ivd} && i \in C,\ v \in V_i,\ d \in D \\
& f_{ijvd} \le (Q_v - 2 q_i)\, x_{ijvd} && v \in V,\ (i,j) \in R_v,\ d \in D \\
& -f_{ijvd} \le (Q_v - 2 q_j)\, x_{ijvd} && v \in V,\ (i,j) \in R_v,\ d \in D
\end{aligned}
```

The first two constraints choose a plan for each customer, and a vehicle for each visit. The third says that the vehicle comes and goes. The fourth counts the trips. It follows from the others that each trip starts and ends at the depot, but counting the trips helps the solver. The fifth one limits the time.

The last three limit the load of each trip. Imagine that goods flow from the depot into *both* ends of a trip, at most $`Q_v`$ into each end, and that each customer takes twice its demand. Then the demand on the trip is at most $`Q_v`$. The last two constraints make sure that goods only flow on roads that the vehicle drives. So a circle that doesn't pass the depot gets no goods, and isn't possible. [Period vehicle routing](../period_vehicle_routing/README.md) explains this in more detail.

As in period vehicle routing, the model fixes the plan of one customer if all days can be shifted.

## Run it

```bash
uv run python or_library/site_dependent_multi_trip_period_routing/gamspy_model.py              # example, fits the demo license
uv run python or_library/site_dependent_multi_trip_period_routing/gamspy_model.py sdmtpvrp1    # needs a full license, and a lot of time
```

All problems from OR-Library are too large for the demo license, so [example.txt](data/example.txt) has a small one that we made up. [instances.csv](instances.csv) lists the ten problems from OR-Library, `sdmtpvrp1` to `sdmtpvrp10`. They have 50 to 1,000 customers, 2 to 6 days and 2 to 13 vehicles.

## Results

CPLEX, GAMSPy's default solver for this model, solved this problem to proven optimality.

| Problem | Customers | Days | Vehicles | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `example` | 7 | 2 | 2 | 120 | 153 | 331.50 | 331.50 | Proven |

The tests get the same cost with a separate method that tries all plans.

A larger problem, `sdmtpvrp1` with 50 customers, 2 days and 2 vehicles, has 5,176 variables and 5,382 constraints. CPLEX found routes that cost 2,746.17 within a time limit of 30 minutes. The lower bound was 2,534.70, so a gap of 7.7% was left. The best known cost is 2,690.41 [1, Table 4.13], which is 2% less. Heuristics found it, so it isn't proven to be the optimum.

## Source

- **Instances:** [OR-Library, site-dependent multi-trip periodic vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/sdmtpvrpinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** F. Alonso, M. J. Alvarez and J. E. Beasley, ["A tabu search algorithm for the periodic vehicle routing problem with multiple vehicle trips and accessibility restrictions"](https://doi.org/10.1057/palgrave.jors.2602405), *Journal of the Operational Research Society* 59(7) (2008), 963–976.
- **Formulation:** our own, based on the one for [period vehicle routing](../period_vehicle_routing/README.md).

References:

1. B. S. Vieira, ["Exact and heuristic algorithms for the traffic counting location problem, the periodic routing problem of offshore supply vessels, and the vehicle routing problem"](https://www.pet.coppe.ufrj.br/images/documentos/teses/2021/Tese_Final_Bruno_Salezze_Vieira.pdf), PhD thesis, Federal University of Rio de Janeiro (2021), Table 4.13.
