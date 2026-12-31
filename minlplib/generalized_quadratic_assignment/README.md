# Generalized quadratic assignment

Some departments need a place. Several of them can share a place, if it has enough space. There is traffic between the departments, and its cost depends on the distance of their places. Each department also has a cost at each place. Find the cheapest assignment.

These are instances of Cordeau and others [2]. MINLPLib has eight larger ones of them, such as `pb302035` and `pb351595` [1]. The [quadratic assignment problem](../../qaplib/quadratic_assignment/README.md) is the special case with one department for each place.

## Formulation

**Sets**

- $`I`$: departments
- $`P`$: places

**Parameters**

- $`f_{ij}`$: cost of the traffic between two departments for a distance of 1 (`traffic` in the code)
- $`d_{pq}`$: distance between two places (`distance`)
- $`c_{ip}`$: cost of a department at a place (`cost`)
- $`a_i`$: size of a department (`size`)
- $`b_p`$: space at a place (`space`)

**Variables**

- $`x_{ip} \in \{0, 1\}`$: 1 if department $`i`$ gets place $`p`$ (`choose`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} \sum_{p \in P} c_{ip} x_{ip} + \sum_{i \in I} \sum_{j \in I} \sum_{p \in P} \sum_{q \in P} f_{ij} d_{pq} x_{ip} x_{jq} \\
\text{s.t.} \quad & \sum_{p \in P} x_{ip} = 1 && \forall i \\
& \sum_{i \in I} a_i x_{ip} \le b_p && \forall p
\end{aligned}
```

The constraints say, in order:

1. Each department gets one place.
2. The departments at a place aren't larger than its space.

CPLEX can't solve the full model in a reasonable time. So the code improves a solution step by step. In each step, only a few departments can move, and CPLEX solves this small problem exactly:

- Either four departments may go to any place,
- or up to nine departments at six of the places may change between these places.

If this doesn't help any more, three random departments have to leave their place, and the search goes on from there. It always goes back to the best solution so far.

## Run it

```bash
uv run python minlplib/generalized_quadratic_assignment/gamspy_model.py           # example
uv run python minlplib/generalized_quadratic_assignment/gamspy_model.py 30-06-95
uv run python minlplib/generalized_quadratic_assignment/gamspy_model.py 30-07-75
```

All instances fit the demo license. [example](data/example.txt) is a small instance that we made up, with 9 departments and 4 places. The names of the others have the number of departments, the number of places and how full the places are in percent. The code downloads them when they are first used.

## Results

This search doesn't prove that a solution is optimal. It stops at the best known cost, which is in the file of the instance.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `example` | 36 | 13 | 6,821 | 6,821 | Computed |
| `30-06-95` | 180 | 36 | 5,160,920 | 5,160,920 [3] | Published |
| `30-07-75` | 210 | 37 | 4,383,923 | 4,383,923 [3] | Published |
| `30-08-55` | 240 | 38 | 3,501,695 | 3,501,695 [3] | Published |

For `example`, the best cost comes from trying all assignments, and the tests repeat this. They also solve its full model, which proves the same cost. For the larger instance `35-15-95`, which is `pb351595` on MINLPLib, the search found a cost of 6,823,684 in ten minutes. This is 2.3% more than the best cost of 6,670,264 on MINLPLib [1].

## Source

- **Problem and data:** the instances of Cordeau and others [2], from the files of [HeuristicLab](https://github.com/heal-research/HeuristicLab/tree/970d10a7a5b40c6d3cd76f7ba3f120da6cefcef7/HeuristicLab.Problems.Instances.CordeauGQAP/3.3/Data) [3]. HeuristicLab has a GPL v3 license. The files of the instances state no license of their own.

References:

1. MINLPLib, instances [`pb302035`](https://www.minlplib.org/pb302035.html) and [`pb351595`](https://www.minlplib.org/pb351595.html).
2. J.-F. Cordeau, M. Gaudioso, G. Laporte and L. Moccia, "A memetic heuristic for the generalized quadratic assignment problem", *INFORMS Journal on Computing* 18 (2006), 433–443.
3. HeuristicLab, problem instances `CordeauGQAP`.
