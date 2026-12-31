# Two-echelon vehicle routing

Goods go from a depot to customers in two steps, the *echelons*. Trucks bring them from the depot to *satellites*, which are small warehouses. There, the goods are loaded into smaller vehicles, which we call vans, and the vans bring them to the customers. Find routes for the trucks and vans, so that they drive as little as possible in total.

- **Trucks:** each truck starts at the depot, visits one or more satellites and returns. Several trucks can bring goods to the same satellite.
- **Vans:** each van starts at a satellite, visits customers and returns to the same satellite. All goods for a customer come in one van. The satellites share the vans, so each satellite can use any number of them.
- **Capacity:** all trucks can carry the same amount, and so can all vans.
- **Distances:** the same in both directions. In the smallest problems, the files give them as whole numbers. In the others, they are straight lines, not rounded.

## Formulation

**Sets**

- $`i, j \in I`$: places. Place 0 is the depot. Then come the satellites $`S`$, and then the customers $`C`$ (`satellite` and `customer` in the code)
- $`t \in T`$: trucks (`truck` in the code)
- $`A`$: pairs $`(i, j)`$ of different places in $`\{0\} \cup S`$, for the trucks (`truck_road` in the code)
- $`E`$: pairs $`(i, j)`$ with $`i \in S \cup C`$, $`j \in C`$ and $`i < j`$, for the vans (`van_road` in the code)

**Parameters**

- $`c_{ij}`$: distance between $`i`$ and $`j`$ (`distance` in the code)
- $`q_i > 0`$: demand of customer $`i`$, and $`q_s = 0`$ for satellites (`demand` in the code)
- $`P`$: capacity of a truck (`data.truck_capacity` in the code)
- $`Q`$: capacity of a van (`data.van_capacity` in the code)
- $`V`$: number of vans (`data.vans` in the code)

**Variables**

- $`x_{tij} \in \{0, 1\}`$: 1 if truck $`t`$ drives from $`i`$ to $`j`$ (`truck_drive` in the code)
- $`g_{tij} \ge 0`$: goods in truck $`t`$ on the way from $`i`$ to $`j`$ (`truck_load` in the code)
- $`u_{ts} \ge 0`$: goods that truck $`t`$ brings to satellite $`s`$ (`unload` in the code)
- $`z_{is} \in \{0, 1\}`$: 1 if customer $`i`$ gets the goods from satellite $`s`$ (`assign` in the code)
- $`y_{ij}`$: how often a van drives between $`i`$ and $`j`$ (`van_drive` in the code). This is 0 or 1, but can be 2 for roads from a satellite, because a route with one customer uses the same road twice.
- $`k_s \in \{0, 1, 2, \dots\}`$: number of van routes from satellite $`s`$ (`routes` in the code)
- $`f_{ij}`$: flow of goods from $`i`$ to $`j`$. It is negative if the goods go from $`j`$ to $`i`$ (`flow` in the code)

**Objective**

```math
\min\quad \sum_{t \in T} \sum_{(i,j) \in A} c_{ij} x_{tij} + \sum_{(i,j) \in E} c_{ij} y_{ij}
```

**Trucks**

```math
\begin{aligned}
& \sum_{j : (i,j) \in A} x_{tij} \le 1 && t \in T,\ i \in \{0\} \cup S \\
& \sum_{j : (i,j) \in A} x_{tij} = \sum_{j : (j,i) \in A} x_{tji} && t \in T,\ i \in \{0\} \cup S \\
& \sum_{j : (j,s) \in A} g_{tjs} - \sum_{j : (s,j) \in A} g_{tsj} = u_{ts} && t \in T,\ s \in S \\
& g_{tij} \le P x_{tij} && t \in T,\ (i,j) \in A \\
& \sum_{t \in T} u_{ts} = \sum_{i \in C} q_i z_{is} && s \in S
\end{aligned}
```

A truck comes to each place at most once, and leaves again. It unloads what it doesn't take along, and never carries more than its capacity. A circle without the depot can't bring goods, so it would only make the distance longer. The last constraint connects the two steps: the trucks bring what the customers of a satellite need.

**Vans**

```math
\begin{aligned}
& \sum_{s \in S} z_{is} = 1 && i \in C \\
& \sum_{j : (i,j) \in E} y_{ij} + \sum_{j : (j,i) \in E} y_{ji} = 2 && i \in C \\
& \sum_{j : (s,j) \in E} y_{sj} = 2 k_s && s \in S \\
& \sum_{s \in S} k_s \le V \\
& y_{ij} + z_{is} - z_{js} \le 1 && (i,j) \in E,\ i \in C,\ s \in S \\
& y_{sj} \le 2 z_{js} && s \in S,\ j \in C \\
& \sum_{j : (j,i) \in E} f_{ji} - \sum_{j : (i,j) \in E} f_{ij} = 2 q_i && i \in C \\
& f_{ij} \le (Q - 2 q_i)\, y_{ij} && (i,j) \in E \\
& -f_{ij} \le (Q - 2 q_j)\, y_{ij} && (i,j) \in E
\end{aligned}
```

The model doesn't decide in which direction a van drives, because both directions have the same length.

- **Routes:** each customer has one satellite. A van comes to each customer and leaves. Each route leaves its satellite and returns, and there are at most $`V`$ routes.
- **Same satellite:** if a van drives between two customers, they have the same satellite. If it drives between a satellite and a customer, the customer belongs to that satellite. So each route ends where it started.
- **Capacity:** imagine that goods flow from the satellite into *both* ends of a route, at most $`Q`$ into each end, and that each customer takes twice the demand. Then twice the demand on the route is at most $`2Q`$, so the demand is at most $`Q`$. The last two constraints make sure that goods only flow on roads that a van drives. So a circle without a satellite gets no goods, and isn't possible. They also use that a customer takes $`2 q_i`$ from the flow before it goes on. This idea comes from [1].

## Run it

```bash
uv run python or_library/two_echelon_vehicle_routing/gamspy_model.py                   # E-n13-k4-4
uv run python or_library/two_echelon_vehicle_routing/gamspy_model.py E-n22-k4-s8-14
uv run python or_library/two_echelon_vehicle_routing/gamspy_model.py E-n33-k4-s1-9     # takes a few minutes
```

The first two fit the demo license.

[instances.csv](instances.csv) lists 105 problems in three sets:

| Set | Problems | Customers | Satellites |
|---|---|---|---|
| 1 | 66, from `E-n13-k4-1` to `E-n13-k4-66` | 12 | 2 |
| 2 | 21, such as `E-n22-k4-s8-14` | 21, 32 or 50 | 2 or 4 |
| 3 | 18, such as `E-n22-k4-s13-14` | 21, 32 or 50 | 2 |

The URL of each problem contains its set.

- **Copy:** OR-Library has these problems in a `.rar` archive, which Python can't unpack. So we use a [copy on GitHub](https://github.com/guimarqu/Two-Echelon-VRP). The files with up to 32 customers have the same numbers in both.
- **Correction:** for 50 customers, the files in OR-Library have a truck capacity of 160 and a van capacity of 400. The copy has these two numbers the other way around. This must be right, because all trucks together could otherwise carry at most 640, but the customers need 777.
- **Set 4:** we left out the fourth set in the archive, with 54 problems. It has a different format, and also limits the number of vans at each satellite.
- **Numbers of the places:** the depot is place 0. Then come the satellites and the customers, in the order of the file. If there are two satellites, the first customer is place 3.

## Results

CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality.

| Problem | Customers | Satellites | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `E-n13-k4-4` | 12 | 2 | 248 | 419 | 218 | 218 [2] | Published |
| `E-n22-k4-s8-14` | 21 | 2 | 590 | 1,076 | 384.96 | 384.96 [3, Table 6.2] | Published |
| `E-n33-k4-s1-9` | 32 | 2 | 1,228 | 2,319 | 730.16 | 730.16 [3, Table 6.2] | Published |

## Source

- **Instances:** [OR-Library, two-echelon vehicle routing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/vrp2einfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** G. Perboli, R. Tadei and D. Vigo, ["The Two-Echelon Capacitated Vehicle Routing Problem: Models and Math-Based Heuristics"](https://doi.org/10.1287/trsc.1110.0368), *Transportation Science* 45(3) (2011), 364–380. G. Perboli contributed the problems to OR-Library.
- **Formulation:** our own, based on [1].

References:

1. R. Baldacci, E. Hadjiconstantinou and A. Mingozzi, ["An Exact Algorithm for the Capacitated Vehicle Routing Problem Based on a Two-Commodity Network Flow Formulation"](https://doi.org/10.1287/opre.1040.0111), *Operations Research* 52(5) (2004), 723–738.
2. The table `Set1_optimal_results.pdf` in OR-Library's archive.
3. R. Roberti, ["Exact Algorithms for Different Classes of Vehicle Routing Problems"](https://amsdottorato.unibo.it/id/eprint/4350/), PhD thesis, University of Bologna (2012).
