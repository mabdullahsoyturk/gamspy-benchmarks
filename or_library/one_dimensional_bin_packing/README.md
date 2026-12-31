# One-dimensional bin packing

Pack items of different sizes into bins that all have the same capacity. Use as few bins as possible.

## Formulation

Think of a bin as a line from position 0 to its capacity. The items lie next to each other on this line, starting at position 0. Bins with the same content are the same, and so are items of the same size. The model therefore doesn't track single bins or items. It counts how many bins have an item of a given size at a given place.

**Sets**

- $`p, q \in P`$: positions in a bin
- $`s \in S`$: item sizes
- $`A`$: places $`(p, s, q)`$ where an item of size $`s`$ can lie between the positions $`p`$ and $`q = p + s`$ (`places` in the code)

**Parameters**

- $`n_s`$: number of items of size $`s`$ (`count` in the code)

**Variables**

- $`x_{psq} \in \{0, 1, 2, \dots\}`$: number of bins with an item of size $`s`$ between the positions $`p`$ and $`q`$ (`pack` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(0,s,q) \in A} x_{0sq} \\
\text{s.t.} \quad & \sum_{(p,s,q) \in A} x_{psq} = n_s && \forall s \in S \\
& \sum_{(p,s,q) \in A} x_{psq} \le \sum_{(q,s,p) \in A} x_{qsp} && \forall p \in P,\ p > 0 \\
& x_{psq} \in \{0, 1, 2, \dots\} && \forall (p,s,q) \in A
\end{aligned}
```

Every bin has exactly one item that starts at position 0, so the objective counts the bins. The first constraint packs all items. In the second, the left side counts the items that start at position $`p`$, and the right side counts the items that end there. An item can only start where another one ends, so there are no gaps.

The list of places comes from [data_loader.py](data_loader.py). The order of the items in a bin doesn't matter, so it only considers bins that are filled from the largest item to the smallest. That leaves far fewer places.

### Why not one variable per item and bin?

The more common model has a binary variable for each combination of item and bin. It is easy to write down, but hard to solve: exchanging two bins gives a different solution with the same value, and the solver has to rule out all of these. For `binpack1-u120_08`, CPLEX quickly proves with the model above that 50 bins is the minimum. With the common model, its best solution still had 51 bins when we stopped it.

## Run it

```bash
uv run python or_library/one_dimensional_bin_packing/gamspy_model.py                      # binpack1-u120_11
uv run python or_library/one_dimensional_bin_packing/gamspy_model.py binpack8-t501_00     # needs a full license
```

The first one fits the demo license.

[instances.csv](instances.csv) lists the eight files, with 20 problems each. The number after `u` or `t` is the number of items. In the problems that start with `t`, three items fill each bin exactly. Some sizes have a decimal, so the loader multiplies all sizes and the capacity by 10.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality.

| Problem | Items | Variables | Constraints | Bins | Reference value | Type |
|---|---|---|---|---|---|---|
| `binpack1-u120_00` | 120 | 2,010 | 184 | 48 | 48 [1] | Published |
| `binpack1-u120_08` | 120 | 2,419 | 195 | 50 | 50 | Proven |
| `binpack1-u120_11` | 120 | 1,916 | 185 | 49 | 49 [1] | Published |
| `binpack4-u1000_00` | 1,000 | 3,217 | 212 | 399 | 399 [1] | Published |
| `binpack5-t60_00` | 60 | 4,798 | 595 | 20 | 20 [1] | Published |
| `binpack8-t501_00` | 501 | 27,989 | 881 | 167 | 167 [1] | Published |

OR-Library lists 51 bins for `binpack1-u120_08`, but says that this value may not be optimal. It says the same about four other problems. The model proves that `u120_08`, `u120_19`, `u250_07` and `u250_12` need one bin fewer than listed, and that the listed value of `u250_13` is optimal.

## Source

- **Instances:** [OR-Library, one-dimensional bin packing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpackinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by E. Falkenauer.
- **Origin:** E. Falkenauer, "A Hybrid Grouping Genetic Algorithm for Bin Packing", working paper, CRIF Industrial Management and Automation (1994), as cited by OR-Library.
- **Formulation:** J. M. Valério de Carvalho, ["Exact Solution of Bin-Packing Problems Using Column Generation and Branch-and-Bound"](https://doi.org/10.1023/A:1018952112615), *Annals of Operations Research* 86 (1999), 629–659. The paper adds variables for unused space, where this model uses an inequality.

References:

1. OR-Library, [one-dimensional bin packing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/binpackinfo.html). The number of bins is in the data files, and the page says which values are proven to be optimal.
