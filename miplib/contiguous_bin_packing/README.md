# Bin packing with contiguity

Items with a width and a height must go into a strip with a fixed width. Each item is cut into vertical pieces of width 1. The pieces of an item must stay in neighboring columns, but each piece can be at a different height. Place all items so that the highest column is as low as possible.

The result is a lower bound for the strip packing problem, where the items can't be cut. J.-F. Côté and others use it for this, and M. Iori submitted several instances to MIPLIB [1, 2, 3].

## Formulation

**Sets**

- $`I`$: items
- $`J = \{1, \dots, W\}`$: columns of the strip

**Parameters**

- $`w_i`$ and $`h_i`$: width and height of the item (`width` and `height`)

**Variables**

- $`x_{ij} \in \{0, 1\}`$: 1 if column $`j`$ is the first column of the item (`start`)
- $`z`$: height of the highest column (`top`)

**Model**

```math
\begin{aligned}
\min \quad & z \\
\text{s.t.} \quad & \sum_{j = 1}^{W - w_i + 1} x_{ij} = 1 && \forall i \\
& \sum_{i} \sum_{k = \max(1,\, j - w_i + 1)}^{\min(j,\, W - w_i + 1)} h_i x_{ik} \le z && \forall j
\end{aligned}
```

The constraints say, in order:

1. Each item has one place, and it ends inside the strip.
2. An item is in column $`j`$ if it starts there or at most $`w_i - 1`$ columns before. No column is higher than $`z`$.

This is the model (12) to (15) of the paper [1].

## Run it

```bash
uv run python miplib/contiguous_bin_packing/gamspy_model.py                 # cl_01_020_01
uv run python miplib/contiguous_bin_packing/gamspy_model.py cl_08_020_09
```

The code downloads the instances when they are first used. The instances with 20 items fit the demo license, except those of class 6.

## Results

| Instance | Items | Width | Variables | Constraints | Height | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `cl_01_020_01` | 20 | 10 | 99 | 30 | 70 | 70 | 70 | Proven |
| `cl_04_020_08` (`bppc4-08`) | 20 | 100 | 1,691 | 120 | 53 | 52 | 53 [2] | Published |
| `cl_08_020_09` | 20 | 100 | 1,215 | 120 | 525 | 525 | 525 | Proven |

- For `cl_04_020_08`, CPLEX stopped after 25 seconds. It has the published value, but no proof.
- MIPLIB has `cl_08_020_09` under the name `bppc8-09`, but without its two widest items. Its value is 472 [3], and a test solves this smaller instance too. The two items have the widths 99 and 97, and no other item is narrow enough to fit beside them. So they only add their heights, 20 and 33. This gives 525 for the whole instance.

## Source

- **Problem:** the paper of J.-F. Côté and others [1].
- **Data:** the classes 1 to 10 in [2DPackLib](https://site.unibo.it/operations-research/en/research/2dpacklib) [4]. The page states no license, so the data is not in this repo. [instances.csv](instances.csv) has the link. The names of the instances have the class, the number of items and a number.

References:

1. J.-F. Côté, M. Dell'Amico and M. Iori, "Combinatorial Benders' cuts for the strip packing problem", *Operations Research* 62(3) (2014), pp. 643-661.
2. MIPLIB 2017, instance [`bppc4-08`](https://miplib.zib.de/instance_details_bppc4-08.html).
3. MIPLIB 2017, instance [`bppc8-09`](https://miplib.zib.de/instance_details_bppc8-09.html).
4. M. Iori, V. L. de Lima, S. Martello and M. Monaci, "2DPackLib: a two-dimensional cutting and packing library", *Optimization Letters* 16 (2022), pp. 471-480.
