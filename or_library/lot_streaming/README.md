# Lot streaming

Several products go through the same machines, in the same order. Each product consists of many identical items. The items of a product are split into a given number of *sublots*. A sublot moves to the next machine as soon as all its items are finished, so several machines can work on the same product at the same time. Find the size and the order of the sublots that finish everything as early as possible.

There are two versions:

- **With intermingling:** sublots of other products can come between the sublots of a product.
- **Without intermingling:** all sublots of a product follow each other.

All machines handle the sublots in the same order. Sizes don't have to be whole numbers.

## Formulation

**Sets**

- $`j \in J`$: products
- $`p \in P = \{1, \dots, |J| \cdot S\}`$: positions in the order of all sublots
- $`k \in K`$: machines, numbered in the order in which items use them

**Parameters**

- $`S`$: number of sublots of each product (`data.sublots` in the code)
- $`n_j`$: number of items of product $`j`$ (`items` in the code)
- $`t_{jk}`$: time that one item of product $`j`$ needs on machine $`k`$ (`unit_time` in the code)

**Variables**

- $`x_{jp} \in \{0, 1\}`$: 1 if the sublot at position $`p`$ is of product $`j`$ (`assign` in the code)
- $`u_{jp} \ge 0`$: number of items of product $`j`$ in the sublot at position $`p`$ (`size` in the code)
- $`e_{pk} \ge 0`$: time when the sublot at position $`p`$ is finished on machine $`k`$ (`end` in the code)
- $`C`$: time when everything is done (`makespan` in the code)

**Model**

```math
\begin{aligned}
\min \quad & C \\
\text{s.t.} \quad & \sum_{j \in J} x_{jp} = 1 && \forall p \in P \\
& \sum_{p \in P} x_{jp} = S && \forall j \in J \\
& \sum_{p \in P} u_{jp} = n_j && \forall j \in J \\
& u_{jp} \le n_j x_{jp} && \forall j \in J,\ p \in P \\
& e_{pk} \ge e_{p-1,k} + \sum_{j \in J} t_{jk} u_{jp} && \forall p \in P,\ k \in K \\
& e_{pk} \ge e_{p,k-1} + \sum_{j \in J} t_{jk} u_{jp} && \forall p \in P,\ k \in K \\
& C \ge e_{pk} && \forall p \in P,\ k \in K \\
& x_{jp} \in \{0, 1\},\ u_{jp} \ge 0,\ e_{pk} \ge 0
\end{aligned}
```

Only the product at position $`p`$ can have items there, so the sum over $`j`$ is the time that this sublot needs on machine $`k`$. The sublot has to wait until the machine has finished the sublot before it, and until it is finished on the machine before. For the first position and the first machine, there is nothing to wait for: $`e_{0k} = e_{p0} = 0`$.

Without intermingling, the first $`S`$ positions have the same product, then the next $`S`$ positions, and so on:

```math
x_{jp} = x_{j,p-1} \qquad \forall j \in J,\ p \in P \text{ with } (p - 1) \bmod S \ne 0
```

## Run it

```bash
uv run python or_library/lot_streaming/gamspy_model.py                             # LS_prob-2_3_1-4
uv run python or_library/lot_streaming/gamspy_model.py LS_prob-3_10_1-3
uv run python or_library/lot_streaming/gamspy_model.py LS_prob-3_10_1-3 separate   # without intermingling
```

`LS_prob-2_3_1-4` is problem `2_3_1` with four sublots for each product. All three fit the demo license.

[instances.csv](instances.csv) lists the only file, `LS_prob`. It is an archive of 400 problems with 1 to 5 products and 3 to 10 machines. The name of a problem gives the number of products, the number of machines and a number from 1 to 10. The number of sublots can be chosen freely.

The files also contain setup times between products. The published results don't include them, so the model leaves them out too.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Sublots per product | Intermingling | Variables | Constraints | Makespan | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `2_3_1` | 1 | Yes | 15 | 28 | 418.00 | 418 [1] | Published |
| `2_3_1` | 4 | Yes | 57 | 100 | 242.05 | 242.05 [1] | Published |
| `2_3_1` | 4 | No | 57 | 112 | 250.13 | 250.13 [1] | Published |
| `2_3_1` | 7 | Yes | 99 | 172 | 229.92 | 229.92 [1] | Published |
| `2_3_1` | 7 | No | 99 | 196 | 236.99 | 236.99 [1] | Published |
| `2_10_10` | 7 | Yes | 197 | 466 | 600.01 | 600.01 [1] | Published |
| `3_3_1` | 3 | Yes | 82 | 123 | 512.57 | 512.57 [1] | Published |
| `3_3_1` | 3 | No | 82 | 141 | 522.32 | 522.32 [1] | Published |
| `3_10_1` | 3 | Yes | 145 | 312 | 1,570.87 | 1,570.87 [1] | Published |
| `3_10_1` | 3 | No | 145 | 330 | 1,583.03 | 1,583.03 [1] | Published |

The library's description lists optimal values for two and three products, rounded to two decimals. A few of them are misprints. For example, it lists 699.06 for `3_9_1` with four sublots and intermingling, but the model finds a schedule that takes only 644.06.

## Source

- **Problems and reference values:** [OR-Library, lot streaming](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/lotstreaminfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by M. Feldmann.
- **Origin:** M. Feldmann and D. Biskup, ["Lot streaming in a multiple product permutation flow shop with intermingling"](https://doi.org/10.1080/00207540600930065), *International Journal of Production Research* 46(1) (2008), 197–216.
- **Formulation:** ours. It gives each sublot a position in the order, like our [flow shop model](../flow_shop/README.md) does with jobs.

References:

1. [LS_description.pdf](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/LS_description.pdf), tables A, B, C, E, F, G and H.
