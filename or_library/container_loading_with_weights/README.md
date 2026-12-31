# Container loading with weight restrictions

Fill a container with boxes. The boxes can be turned, but they can't overlap, and each box can only carry a limited load. Choose which boxes to load, so that as much of the container as possible is filled.

This is [container loading](../container_loading/README.md) with one container and limits on the load. We make these assumptions about the load:

- **Loads go straight down.** Each point of a box carries the boxes right above that point, including those that are higher up. The strength of a box is the largest load that it can carry on each square centimeter. It depends on which side of the box is vertical.
- **Boxes don't have to be supported from below.** The model for container loading makes the same assumption.

## Formulation

A *shape* is a box turned in some way. The model decides where the corner of each box is that is closest to the corner $`(0, 0, 0)`$ of the container. [data_loader.py](data_loader.py) lists the possible positions:

- **Along the length and the width,** boxes near the start of the container are pushed to the start until they touch another box or the side. The other boxes are pushed to the end in the same way. So a box starts, or ends, at a sum of sizes of other boxes. This is known as *meet in the middle* [1].
- **Along the height,** a box starts at 0, or on top of a box that can carry it. Boxes further down don't have to be below the new box, so they don't always carry it.

> [!IMPORTANT]
> Without limits on the load, these positions are enough to find the best loading. With them, a better loading could exist at other positions along the length and the width, because pushing a box to the side can put its load on another box. The heights are complete: if a box is lowered until it rests on another one, the boxes below it stay the same.

**Sets**

- $`t \in T`$: types of boxes
- $`s \in S`$: shapes, and $`S_t \subseteq S`$: shapes of a box of type $`t`$ (`shape_of` in the code)
- $`W \subseteq S`$: weak shapes, which can't even carry the lightest box (`weak` in the code)
- $`F`$: combinations $`(s, x, y, z)`$ where shape $`s`$ can start at $`(x, y, z)`$ (`fits` in the code)
- $`P`$: points $`(u, v, w)`$ where overlaps and loads are checked
- $`C_{uvw} \subseteq F`$: combinations where the shape lies over the point $`(u, v, w)`$ (`covers_x`, `covers_y` and `covers_z` in the code)
- $`A_{uvw} \subseteq F`$: combinations where the shape lies above the point $`(u, v, w)`$, so that it lies over $`u`$ and $`v`$, but starts higher than $`w`$
- $`B_{uvw} \subseteq F`$: combinations where a weak shape lies below the point $`(u, v, w)`$, so that it lies over $`u`$ and $`v`$, but ends at $`w`$ or lower

**Parameters**

- $`n_t`$: number of boxes of type $`t`$ (`count` in the code)
- $`a_s`$: share of the volume of the container that shape $`s`$ takes (`share` in the code)
- $`g_s`$: weight on each square centimeter below shape $`s`$, in grams (`pressure` in the code)
- $`h_s`$: largest load on each square centimeter of shape $`s`$, in grams (`strength` in the code)
- $`M = \max_{s \in S} (g_s + h_s)`$: no box together with its load is heavier than this on a square centimeter (`any_load` in the code)

**Variable**

- $`p_{sxyz} \in \{0, 1\}`$: 1 if a box with shape $`s`$ starts at $`(x, y, z)`$ (`place` in the code)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{(s,x,y,z) \in F} a_s p_{sxyz} \\
\text{s.t.} \quad & \sum_{(s,x,y,z) \in F:\ s \in S_t} p_{sxyz} \le n_t && \forall t \in T \\
& \sum_{(s,x,y,z) \in C_{uvw} \cup B_{uvw}} p_{sxyz} \le 1 && \forall (u, v, w) \in P \\
& \sum_{(s,x,y,z) \in A_{uvw}} g_s p_{sxyz} \le M - \sum_{(s,x,y,z) \in C_{uvw}} (M - h_s) p_{sxyz} && \forall (u, v, w) \in P \\
& p_{sxyz} \in \{0, 1\}
\end{aligned}
```

- **The first constraint** says that there are only $`n_t`$ boxes of type $`t`$.
- **The second one** prevents overlaps: at most one box lies over each point. Nothing can stand on a weak shape, so it also blocks all points above it. The third constraint would be enough to prevent that, but this version helps the solver a lot.
- **The third one** limits the load. If a box with shape $`s`$ lies over the point, the right side is $`h_s`$. If no box does, it is $`M`$, which is never too small.

Not all positions have to be checked. Along the length and the width, a point isn't needed if every box over it also lies over the next one.

## Run it

```bash
uv run python or_library/container_loading_with_weights/gamspy_model.py               # example-1, fits the demo license
uv run python or_library/container_loading_with_weights/gamspy_model.py wtpack1-44    # needs a full license, and a lot of time
```

[instances.csv](instances.csv) lists seven files, `wtpack1` to `wtpack7`, with 100 problems each. `wtpack1-44` is problem 44 in `wtpack1`. The containers and the boxes are the same as in `thpack1` to `thpack7` for container loading. All real problems are too large for the demo license, so [example.txt](data/example.txt) has a small one that we made up.

## Results

OR-Library lists no reference values, and we found no published optimal ones. CPLEX, GAMSPy's default solver for this model, solved the example to proven optimality.

| Problem | Types | Boxes | Variables | Constraints | Filled share | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `example-1` | 3 | 7 | 101 | 93 | 65.00% | 65.00% | Proven |
| `wtpack1-44` | 3 | 142 | 14,992 | 20,483 | 31.63% | 34.64% to 39.09% | Bounded |

For `example-1`, the tests also try all possible loadings, at any position. Without limits on the load, 95% of its container can be filled.

`wtpack1-44` is too hard for this model. After 30 minutes, the best loading that CPLEX had found fills 31.63% of the container. It had proven nothing about the optimum, because its upper bound was above 100%. The optimum itself lies in the range in the table.

The range for `wtpack1-44` comes from two arguments:

- **At least 34.64%:** [this loading](data/wtpack1-44-loading.csv) has 51 boxes and fills 10,422,334 cm³. CPLEX found it in a separate search that started from another good loading. The tests check that it is allowed, and that the model accepts it.
- **At most 39.09%:** a cubic centimeter of each box weighs 1 g. A box of type 1 can carry 67.62 g on a square centimeter, so 67.62 cm of other boxes. The other types can't carry any box. So the highest possible stack at one point has two boxes of type 1 with 25 cm, and one box of type 3 with 36 cm. That is 86 cm of the 220 cm.

`wtpack1-44` is by far the smallest of the 700 real problems, and most of them need more than a million variables.

## Source

- **Instances:** [OR-Library, container loading with weight restrictions](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/conloadinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by E. E. Bischoff.
- **Origin:** M. S. W. Ratcliff and E. E. Bischoff, ["Allowing for weight considerations in container loading"](https://doi.org/10.1007/BF01545534), *OR Spektrum* 20(1) (1998), 65–71.
- **Formulation:** L. Junqueira, R. Morabito and D. Sato Yamashita, ["Three-dimensional container loading models with cargo stability and load bearing constraints"](https://doi.org/10.1016/j.cor.2010.07.017), *Computers & Operations Research* 39(1) (2012), 74–85. We added the weak shapes.

References:

1. J.-F. Côté and M. Iori, ["The Meet-in-the-Middle Principle for Cutting and Packing Problems"](https://doi.org/10.1287/ijoc.2018.0806), *INFORMS Journal on Computing* 30(4) (2018), 646–661.
