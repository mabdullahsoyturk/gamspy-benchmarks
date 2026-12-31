# Constrained non-guillotine cutting

Cut smaller rectangular pieces from one large plate, to get the highest total value. Each piece has a value, and a lowest and a highest number that can be cut. The pieces can lie anywhere on the plate, as long as they don't overlap. They can't be rotated.

In guillotine cutting, every cut has to go through the whole plate. That rule doesn't apply here.

## Formulation

All pieces can be pushed to the left and down until they touch another piece or the side of the plate. So the left and lower side of each piece is at 0 or at a sum of sizes of other pieces, and the model only needs these positions. [data_loader.py](data_loader.py) lists them.

**Sets**

- $`i \in I`$: pieces
- $`x, u \in X`$: positions along the length of the plate
- $`y, v \in Y`$: positions along the width of the plate
- $`F`$: triples $`(i, x, y)`$ where piece $`i`$ stays on the plate if its lower left corner is at $`(x, y)`$ (`fits` in the code)
- $`O_{uv} \subseteq F`$: placements $`(i, x, y)`$ in which the piece lies over the point $`(u, v)`$. The code splits this into `covers_x` and `covers_y`.

**Parameters**

- $`w_i`$: value of piece $`i`$ (`value` in the code)
- $`l_i`$, $`h_i`$: lowest and highest number of pieces $`i`$ (`lowest` and `highest` in the code)

**Variables**

- $`p_{ixy} \in \{0, 1\}`$: 1 if a piece $`i`$ has its lower left corner at $`(x, y)`$ (`place` in the code)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{(i,x,y) \in F} w_i p_{ixy} \\
\text{s.t.} \quad & \sum_{(i,x,y) \in O_{uv}} p_{ixy} \le 1 && \forall u \in X,\ v \in Y \\
& l_i \le \sum_{(x,y) : (i,x,y) \in F} p_{ixy} \le h_i && \forall i \in I \\
& p_{ixy} \in \{0, 1\} && \forall (i,x,y) \in F
\end{aligned}
```

The first constraint prevents overlaps. It is enough to check the points $`(u, v)`$: if two pieces overlap, the lower left corner of the overlap is one of these points. The second constraint is split into `at_least` and `at_most` in the code.

## Run it

```bash
uv run python or_library/constrained_non_guillotine_cutting/gamspy_model.py               # ngcutap-9
uv run python or_library/constrained_non_guillotine_cutting/gamspy_model.py ngcutap-14    # needs a full license
```

The first one fits the demo license.

Each file contains several problems. [instances.csv](instances.csv) lists the five files, with 672 problems in total:

- `ngcutap` has 21 problems from the literature.
- `ngcutcon` has the same 21 problems, but some pieces must be cut a number of times.
- `ngcutfs1`, `ngcutfs2` and `ngcutfs3` have 210 problems each, with plates of 100 by 100. They are much larger: most of them would need hundreds of thousands of variables or more.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality. It also proved that `ngcutcon-10` has no solution, which matches the report [1].

| Problem | Plate | Pieces | Variables | Constraints | Total value | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `ngcutap-1` | 10 × 10 | 5 | 60 | 73 | 164 | 164 [1] | Published |
| `ngcutap-2` | 10 × 10 | 7 | 250 | 114 | 230 | 230 [1] | Published |
| `ngcutap-3` | 10 × 10 | 10 | 347 | 110 | 247 | 247 [1] | Published |
| `ngcutap-4` | 15 × 10 | 5 | 68 | 60 | 268 | 268 [1] | Published |
| `ngcutap-5` | 15 × 10 | 7 | 109 | 94 | 358 | 358 [1] | Published |
| `ngcutap-6` | 15 × 10 | 10 | 552 | 160 | 289 | 289 [1] | Published |
| `ngcutap-7` | 20 × 20 | 5 | 571 | 290 | 430 | 430 [1] | Published |
| `ngcutap-8` | 20 × 20 | 7 | 343 | 214 | 834 | 834 [1] | Published |
| `ngcutap-9` | 20 × 20 | 10 | 1,201 | 362 | 924 | 924 [1] | Published |
| `ngcutap-10` | 30 × 30 | 5 | 213 | 199 | 1,452 | 1,452 [1] | Published |
| `ngcutap-11` | 30 × 30 | 7 | 968 | 574 | 1,688 | 1,688 [1] | Published |
| `ngcutap-12` | 30 × 30 | 10 | 2,233 | 860 | 1,865 | 1,865 [1] | Published |
| `ngcutap-13` | 30 × 30 | 7 | 825 | 344 | 1,178 | 1,178 [1] | Published |
| `ngcutap-14` | 30 × 30 | 15 | 2,044 | 516 | 1,270 | 1,270 [1] | Published |
| `ngcutcon-2` | 10 × 10 | 7 | 250 | 114 | 225 | 225 | Proven |

The other problems in `ngcutap` are larger, and we haven't solved them here.

The report lists 225 as the best known value of `ngcutcon-2`, but not as optimal.

## Source

- **Instances:** [OR-Library, constrained non-guillotine cutting](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/ngcutinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin of `ngcutap-1` to `ngcutap-12`, and of the formulation:** J. E. Beasley, ["An Exact Two-Dimensional Non-Guillotine Cutting Tree Search Procedure"](https://doi.org/10.1287/opre.33.1.49), *Operations Research* 33 (1985), 49–64.
- **Origin of the files:** J. E. Beasley, ["A Population Heuristic for Constrained Two-Dimensional Non-Guillotine Cutting"](https://doi.org/10.1016/S0377-2217(03)00139-5), *European Journal of Operational Research* 156 (2004), 601–627.

References:

1. R. Alvarez-Valdes, F. Parreño and J. M. Tamarit, ["A GRASP Algorithm for Constrained Two-Dimensional Non-Guillotine Cutting Problems"](https://www.uv.es/sestio/TechRep/tr01-04.pdf), technical report, University of Valencia (2004), tables 6 and 9.
