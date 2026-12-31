# Strip packing

Pack rectangular items into a strip that has a fixed width, and use as little height as possible. The items can't overlap, and each item can be turned by 90 degrees.

## Formulation

All sizes are whole numbers, so the strip is divided into squares of 1 by 1, and the items lie on whole positions. A shape is an item in one of its two directions. Items of the same size are counted together.

The model needs a highest possible height $`\bar{H}`$. [data_loader.py](data_loader.py) gets it from a simple packing in rows.

**Sets**

- $`i \in I`$: items (sizes)
- $`s \in S`$: shapes, with $`S_i`$ the one or two shapes of item $`i`$ (`shape_of` in the code)
- $`x, u \in \{0, \dots, W - 1\}`$: columns, for a strip of width $`W`$
- $`y, v \in \{0, \dots, \bar{H} - 1\}`$: rows
- $`F`$: triples $`(s, x, y)`$ where shape $`s`$ stays within the strip if its lower left corner is at $`(x, y)`$ (`fits` in the code)
- $`O_{uv} \subseteq F`$: placements $`(s, x, y)`$ in which the shape lies over the square $`(u, v)`$. The code splits this into `covers_x` and `covers_y`.

**Parameters**

- $`n_i`$: number of items $`i`$ (`count` in the code)
- $`t_{sy}`$: height of the upper side of shape $`s`$ if its lower side is at $`y`$ (`top` in the code)
- $`\underline{H}`$: the total area of the items, divided by the width of the strip and rounded up

**Variables**

- $`p_{sxy} \in \{0, 1\}`$: 1 if a shape $`s`$ has its lower left corner at $`(x, y)`$ (`place` in the code)
- $`h \in [\underline{H}, \bar{H}]`$: used height of the strip (`height` in the code)

**Model**

```math
\begin{aligned}
\min \quad & h \\
\text{s.t.} \quad & \sum_{s \in S_i} \sum_{(x,y) : (s,x,y) \in F} p_{sxy} = n_i && \forall i \in I \\
& \sum_{(s,x,y) \in O_{uv}} p_{sxy} \le 1 && \forall u, v \\
& \sum_{(s,x,y) \in O_{uv}} t_{sy} \, p_{sxy} \le h && \forall u, v \\
& \underline{H} \le h \le \bar{H} \\
& p_{sxy} \in \{0, 1\} && \forall (s,x,y) \in F
\end{aligned}
```

The first constraint packs all items. The second one prevents overlaps. The third one keeps every item below the used height.

## Run it

```bash
uv run python or_library/strip_packing/gamspy_model.py                # strip1-C1P1
uv run python or_library/strip_packing/gamspy_model.py strip1-C1P2
```

Both need a full license. [test_strip_packing.py](test_strip_packing.py) has a very small problem that fits the demo license.

The file `strip1` contains 21 problems in seven categories. `strip1-C1P2` is the second problem in category 1. The categories have between 16 and 197 items. The model grows quickly with the size of the strip, so it is only suitable for the small problems.

OR-Library also has a second file, `strip3`, with 70 problems. They aren't included here, because their optimal size is 200 by 200, which is far too large for this model.

## Results

The problems were made by cutting a rectangle into items, so the optimal heights are known. CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Strip width | Items | Variables | Constraints | Height | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `strip1-C1P1` | 20 | 16 | 9,620 | 1,016 | 20 | 20 [1] | Published |
| `strip1-C1P2` | 20 | 17 | 6,659 | 1,051 | 20 | 20 [1] | Published |
| `strip1-C1P3` | 20 | 16 | 8,300 | 1,093 | 20 | 20 [1] | Published |
| `strip1-C2P3` | 40 | 25 | 17,004 | 1,379 | 15 | 15 [1] | Published |

`strip1-C2P3` takes much longer than the others, so the tests leave it out.

## Source

- **Instances:** [OR-Library, two-dimensional strip packing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/stripinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** E. Hopper and B. C. H. Turton, ["An Empirical Investigation of Meta-Heuristic and Heuristic Algorithms for a 2D Packing Problem"](https://doi.org/10.1016/S0377-2217(99)00357-4), *European Journal of Operational Research* 128 (2001), 34–57.
- **Formulation:** written for this repo. It places items on whole positions, like the model for [constrained non-guillotine cutting](../constrained_non_guillotine_cutting/README.md).

References:

1. Table 1 of [strip1.txt](data/strip1.txt), which lists the optimal height of each category.
