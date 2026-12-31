# EnLight puzzle

Some lamps on a square board are on. A move changes one lamp and its neighbors above, below, left and right: lamps that are on go off, and the others go on. Switch all lamps off with the fewest moves.

The game EnLight is by FeejoSoft, and A. Zymolka submitted it to MIPLIB [1, 2].

## Formulation

**Sets**

- $`R`$: rows
- $`C`$: columns

**Parameters**

- $`s_{rc}`$: 1 if the lamp is on at the start, otherwise 0 (`on` in the code)

**Variables**

- $`x_{rc} \in \{0, 1\}`$: 1 if this lamp is pressed (`press`). Pressing a lamp twice changes nothing, so once is enough.
- $`y_{rc} \ge 0`$, integer: half of the number of changes (`half`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{r \in R} \sum_{c \in C} x_{rc} \\
\text{s.t.} \quad & s_{rc} + x_{rc} + x_{r-1,c} + x_{r+1,c} + x_{r,c-1} + x_{r,c+1} = 2 y_{rc} && \forall r, c
\end{aligned}
```

Terms outside of the board are left out. A lamp that is on at the start needs an odd number of changes, and the others need an even number. So with the start, the sum is always even.

## Run it

```bash
uv run python miplib/enlight_puzzle/gamspy_model.py                # enlight8
uv run python miplib/enlight_puzzle/gamspy_model.py enlight_hard
```

In `enlight8`, the board has 8 rows and 8 columns, and only the lamp in the first corner is on. Other numbers give other sizes. `enlight_hard` is a level of the game with 10 rows and 10 columns, and its lamps are in the [data](data/enlight_hard.txt) folder. All instances below fit the demo license.

## Results

CPLEX proved all these results.

| Instance | Variables | Constraints | Moves | Reference value | Type |
|---|---|---|---|---|---|
| `enlight8` | 128 | 64 | 27 | 27 [1] | Published |
| `enlight_hard` | 200 | 100 | 37 | 37 [1] | Published |
| `enlight13` | 338 | 169 | 71 | 71 [2] | Published |
| `enlight15` | 450 | 225 | 69 | 69 [2] | Published |
| `enlight4` | 32 | 16 | no solution | no solution [2] | Published |
| `enlight9` | 162 | 81 | no solution | no solution [2] | Published |
| `enlight11` | 242 | 121 | no solution | no solution [2] | Published |
| `enlight16` | 512 | 256 | no solution | no solution [2] | Published |

On some boards, different moves can have the same result. Then other results can't be reached at all, and the puzzle can have no solution. If different moves never have the same result, as in `enlight8`, there is exactly one solution, and the minimum doesn't matter.

## Source

- **Problem and data:** the [submission](https://miplib2010.zib.de/contrib/miplib2003-contrib/AdrianZymolka/) of A. Zymolka to MIPLIB [2]. It states no license. Only the lamps at the start are used here. There is no `instances.csv`, because the other boards only have a size.

References:

1. MIPLIB 2017, instances [`enlight8`](https://miplib.zib.de/instance_details_enlight8.html) and [`enlight_hard`](https://miplib.zib.de/instance_details_enlight_hard.html).
2. A. Zymolka, description of the model `enlight`, with the solutions of the sizes 4 to 16 and `enlight_hard`. It is on the page of the submission.
