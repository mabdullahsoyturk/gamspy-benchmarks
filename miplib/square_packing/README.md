# Packing rectangles into the smallest square

A chip has parts with the shape of rectangles. Place them on a square without overlap, and make the square as small as possible. Each rectangle may be turned by 90 degrees.

X. Liu submitted this problem to MIPLIB with 33 rectangles [1]. The best packing for all of them is still not known.

## Formulation

**Sets**

- $`I`$: rectangles
- $`A = \{x, y\}`$: directions

**Parameters**

- $`l_{ia}`$: width ($`a = x`$) or height ($`a = y`$) of the rectangle (`side`)
- $`l'_{ia}`$: the same after a turn (`other`)
- $`M`$: side of a square that is large enough. `find_square` finds it with a simple packing.

**Variables**

- $`s`$: side of the square, between the root of the total area and $`M`$ (`size`)
- $`p_{ia} \ge 0`$: lower left corner of the rectangle (`position`)
- $`t_i \in \{0, 1\}`$: 1 if the rectangle is turned (`turn`)
- $`b_{ija} \in \{0, 1\}`$: 1 if $`i`$ ends before $`j`$ starts in this direction (`before`)

**Model**

```math
\begin{aligned}
\min \quad & s \\
\text{s.t.} \quad & p_{ia} + l_{ia} + (l'_{ia} - l_{ia}) t_i \le s && \forall i, a \\
& \sum_{a} (b_{ija} + b_{jia}) \ge 1 && \forall i < j \\
& p_{ia} + l_{ia} + (l'_{ia} - l_{ia}) t_i \le p_{ja} + M (1 - b_{ija}) && \forall i \ne j,\ a
\end{aligned}
```

The constraints say, in order:

1. All rectangles are inside the square.
2. Two rectangles are next to each other in at least one direction.
3. If $`i`$ is before $`j`$, then $`j`$ starts where $`i`$ ends, or later.

## Run it

```bash
uv run python miplib/square_packing/gamspy_model.py        # the first 8 rectangles
uv run python miplib/square_packing/gamspy_model.py 9
uv run python miplib/square_packing/gamspy_model.py 33
```

The model with up to 28 rectangles fits the demo license. All 33 need a full license.

## Results

CPLEX proved the results for 7, 8 and 9 rectangles.

| Rectangles | Variables | Constraints | Side | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|
| 7 | 106 | 119 | 578 | 578 | 578 | Proven |
| 8 | 137 | 156 | 600 | 600 | 600 | Proven |
| 9 | 172 | 198 | 606 | 606 | 606 | Proven |
| 33 (`liu`) | 2,210 | 2,706 | 1,136 | 1,073 | 1,076 [1] | Published |

For all 33 rectangles, we had one minute. They have an area of 1,149,192, so the side is at least 1,073. The value 1,076 is the best known one, and MIPLIB lists the instance as open.

## Source

- **Problem and data:** the model `liumip` of X. Liu in the [collection of models](https://miplib.zib.de/downloads/models.zip) of MIPLIB 2017 [1]. It states no license. Only the sizes of the rectangles are used here, and they are in [data_loader.py](data_loader.py). There is no `instances.csv`, because this is the only list.

References:

1. MIPLIB 2017, instance [`liu`](https://miplib.zib.de/instance_details_liu.html).
