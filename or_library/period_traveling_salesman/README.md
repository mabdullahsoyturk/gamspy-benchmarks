# Period traveling salesman

A salesman starts at a depot each day, visits some customers and returns. Each customer needs a certain number of visits in a period of several days, and has a list of *plans* to choose from. A plan is a set of days. Choose a plan for each customer and a tour for each day, so that the total distance is as short as possible.

- **Plans:** for example, a customer with two visits in four days could have the plans "days 1 and 3" and "days 2 and 4".
- **Tours:** there is exactly one tour on each day, with at least one customer [1, section 4.2.1].
- **Distances:** straight lines, not rounded.

This is [period vehicle routing](../period_vehicle_routing/README.md) with one vehicle and without goods.

## Formulation

The model doesn't decide in which direction a tour is driven, because both directions have the same length.

**Sets**

- $`i, j, k \in I`$: places. Place 0 is the depot, and $`C = I \setminus \{0\}`$ are the customers (`customer` in the code)
- $`d \in D`$: days
- $`p \in P`$: plans, and $`P_i \subseteq P`$: plans that customer $`i`$ can have (`allowed` in the code)
- $`P_{id} \subseteq P_i`$: those with a visit on day $`d`$ (`visit_day` in the code)
- $`R`$: roads, which are the pairs $`(i, j)`$ with $`i < j`$ (`road` in the code)
- $`S \in \mathcal{S}`$: subtours found so far. Each one is a set of customers (`subtour` and `inside` in the code)

**Parameters**

- $`c_{ij}`$: distance between $`i`$ and $`j`$ (`distance` in the code)

**Variables**

- $`z_{ip} \in \{0, 1\}`$: 1 if customer $`i`$ gets plan $`p`$ (`choose` in the code)
- $`v_{id}`$: 1 if customer $`i`$ has a visit on day $`d`$, otherwise 0 (`visit` in the code)
- $`x_{ijd}`$: how often the tour of day $`d`$ goes between $`i`$ and $`j`$ (`drive` in the code). This is 0 or 1, but can be 2 for roads from the depot, because a tour with one customer uses the same road twice.

**Model**

```math
\begin{aligned}
\min\quad & \sum_{(i,j) \in R} \sum_{d \in D} c_{ij} x_{ijd} \\
\text{s.t.}\quad & \sum_{p \in P_i} z_{ip} = 1 && i \in C \\
& v_{id} = \sum_{p \in P_{id}} z_{ip} && i \in C,\ d \in D \\
& \sum_{j : (i,j) \in R} x_{ijd} + \sum_{j : (j,i) \in R} x_{jid} = 2 v_{id} && i \in C,\ d \in D \\
& \sum_{j : (0,j) \in R} x_{0jd} = 2 && d \in D \\
& x_{ijd} \le v_{id} && (i,j) \in R,\ i \in C,\ d \in D \\
& x_{ijd} \le v_{jd} && (i,j) \in R,\ i \in C,\ d \in D \\
& \sum_{(i,j) \in R : i, j \in S} x_{ijd} \le \sum_{i \in S} v_{id} - v_{kd} && S \in \mathcal{S},\ k \in S,\ d \in D
\end{aligned}
```

Each customer gets one plan, which decides the days with a visit. On these days, the tour comes to the customer and leaves. One tour leaves the depot each day and returns. The next two constraints say that a road between two customers is only used if both have a visit. They follow from the others, but they help the solver.

So far, the solution can contain *subtours*: round trips that don't pass the depot. The last constraint forbids those that we have found. If $`n`$ customers of a subtour have a visit on some day, a round trip through them would use $`n`$ roads, but the constraint only allows $`n - 1`$. There are far too many possible subtours to list them all. So we start without any, solve the model, add the subtours in the solution, and repeat until there are none. The last solution is then the best one for the full problem. The model for the [symmetric TSP](../../tsplib/symmetric_tsp/README.md) works in the same way.

Suppose that we shift all visits by some days, and the last days become the first. If all plans can be shifted like this, so can the best tours, and the distance stays the same. The code finds out if this is the case, and then fixes the plan of one customer. This leaves out many equally good solutions.

## Run it

```bash
uv run python or_library/period_traveling_salesman/gamspy_model.py        # example
uv run python or_library/period_traveling_salesman/gamspy_model.py p01
```

`example` fits the demo license, but `p01` doesn't. [example](data/example) is a small problem that we made up.

[instances.csv](instances.csv) lists 33 published problems, `p01` to `p23` and `pr01` to `pr10`, with 48 to 288 customers and 2 to 10 days. OR-Library has four files for this problem, but doesn't describe their format. It links to the files that we use. The code downloads them when they are first used.

## Results

CPLEX, GAMSPy's default solver for this model, solved both problems in this table to proven optimality. The number of constraints is for the first round, without subtours.

| Problem | Customers | Days | Variables | Constraints | Distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `example` | 10 | 4 | 290 | 454 | 471.03 | 471.03 | Proven |
| `p01` | 50 | 2 | 2,750 | 5,152 | 432.10 | 432.10 [1, Table 13] | Published |

For `example`, the tests get the same distance with a separate method that tries all plans.

In `p01`, each customer needs only one visit. So the best solution visits a single customer close to the depot on one day, and all others on the other day.

A larger problem, `p16` with 48 customers and 4 days, starts with 5,056 variables and 9,460 constraints. It wasn't finished after 30 minutes and 142 rounds, and there were still subtours. So there is no solution yet, only a lower bound of 656.12. The best known distance is 660.12 [1, Table 13], so the gap is 0.6%. The bound was already reached in the second round. The left and right halves of `p16` are mirror images. So there are probably many similar subtours, and the model has to forbid them one after another.

## Source

- **Instances:** [collection of J.-F. Cordeau](http://neumann.hec.ca/chairedistributique/data/ptsp/), linked from [OR-Library, period traveling salesman](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/periodtspinfo.html). The [format](http://neumann.hec.ca/chairedistributique/data/README.TXT) is described there. The collection doesn't state a license.
- **Origin:** N. Christofides and J. E. Beasley, ["The period routing problem"](https://doi.org/10.1002/net.3230140205), *Networks* 14(2) (1984), 237–256. Many of the problems come from later papers, such as J.-F. Cordeau, M. Gendreau and G. Laporte, ["A tabu search heuristic for periodic and multi-depot vehicle routing problems"](https://doi.org/10.1002/%28SICI%291097-0037%28199709%2930:2%3C105::AID-NET5%3E3.0.CO;2-G), *Networks* 30(2) (1997), 105–119.
- **Formulation:** our own, based on the model for the symmetric TSP.

References:

1. V. C. Hemmelmayr, K. F. Doerner and R. F. Hartl, ["A variable neighborhood search heuristic for periodic routing problems"](https://doi.org/10.1016/j.ejor.2007.08.048), *European Journal of Operational Research* 195(3) (2009), 791–802. Our page and table numbers are from the [free version](https://prolog.univie.ac.at/research/publications/downloads/Hem_2009_318.pdf).
