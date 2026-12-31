# Peg solitaire

A board has holes, and all of them but one have a peg. In each move, a peg jumps over a neighbor into the empty hole behind it, and this neighbor is removed. Pegs jump along rows and columns. Find jumps that leave only one peg.

H. Dan and K. Fujii submitted the European board with 37 holes to MIPLIB, with the empty hole in `a3` [1, 2].

## Formulation

**Sets**

- $`H`$: holes
- $`J`$: possible jumps
- $`T`$: moves. Each move removes one peg, so there is one move less than there are pegs.

Jump $`j`$ goes from hole $`s_j`$ over hole $`o_j`$ to hole $`e_j`$ (`start`, `over` and `end` in the code).

**Parameters**

- $`p_{h0}`$: 1 if hole $`h`$ has a peg at the start (`at_start`)

**Variables**

- $`y_{jt} \in \{0, 1\}`$: 1 if this is the jump of move $`t`$ (`jump`)
- $`p_{ht} \in \{0, 1\}`$: 1 if the hole has a peg after move $`t`$ (`peg`)

**Model**

```math
\begin{aligned}
& \sum_{j \in J} y_{jt} = 1 && \forall t \\
& p_{ht} = p_{h,t-1} - \sum_{j : h \in \{s_j, o_j\}} y_{jt} + \sum_{j : e_j = h} y_{jt} && \forall h, t \\
& \sum_{j : h \in \{s_j, o_j\}} y_{jt} \le p_{h,t-1} && \forall h, t \\
& \sum_{j : e_j = h} y_{jt} \le 1 - p_{h,t-1} && \forall h, t
\end{aligned}
```

The constraints say, in order:

1. Each move is one jump.
2. A jump removes two pegs from their holes and adds one in the empty hole.
3. The jumping peg and its neighbor are there.
4. The hole behind them is empty.

The last two constraints also follow from the second one, because $`p_{ht}`$ is always 0 or 1. They help the solver.

There is no objective, because the number of moves already leaves one peg. The model in MIPLIB minimizes the number of pegs after the last move instead, and this is always 1.

If the last peg must be in a given hole, its variable for the last move is fixed to 1.

## Run it

```bash
uv run python miplib/peg_solitaire/gamspy_model.py               # small
uv run python miplib/peg_solitaire/gamspy_model.py english
uv run python miplib/peg_solitaire/gamspy_model.py european_a3
```

The boards are in the [data](data/) folder. `small` has 4 rows and 4 columns, and it fits the demo license. In `english`, the empty hole is in the middle, and the last peg must be there too.

## Results

| Instance | Holes | Variables | Constraints | Pegs at the end | Reference value | Type |
|---|---|---|---|---|---|---|
| `small` | 16 | 672 | 686 | 1 | | |
| `english` | 33 | 3,379 | 3,100 | 1 | | |
| `european_a3` (`peg-solitaire-a3`) | 37 | 4,515 | 3,920 | 1 | 1 [1] | Published |

The model in MIPLIB has 4,552 variables, because it also has variables for the board at the start.

## Source

- **Problem:** the submission of H. Dan and K. Fujii to MIPLIB [2]. It states no license. Only the European board and its empty hole are used here.
- **Data:** the other boards are written for this example. There is no `instances.csv`, because all boards are in this folder.

References:

1. MIPLIB 2017, instance [`peg-solitaire-a3`](https://miplib.zib.de/instance_details_peg-solitaire-a3.html).
2. H. Dan and K. Fujii, model `peg_solitaire.mod`. It is in the [collection of models](https://miplib.zib.de/download.html) of MIPLIB 2017.
