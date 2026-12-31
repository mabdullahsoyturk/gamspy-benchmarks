# Protein design

A protein is a long chain, and each position in it has one of 20 amino acids, which can have different shapes. Some positions of a known protein are open. Choose an amino acid and its shape for each of them, so that the protein has the lowest energy. Each choice has an energy, and so do the choices for each two positions together. Some choices don't fit together.

D. Allouche and others solved such problems as weighted constraint satisfaction problems [1]. The instances are from the MiniZinc benchmarks, and MIPLIB has some of them [2, 3].

## Formulation

**Sets**

- $`I`$: open positions. $`P`$ is the set of all pairs $`(i, j)`$ of them (`pair`).
- $`A_i`$: choices for position $`i`$, each with an amino acid and its shape (`possible`)
- $`F`$: choices $`(i, a, j, b)`$ for two positions that fit together (`fit`)

**Parameters**

- $`e_{ia}`$: energy of the choice (`energy`)
- $`q_{iajb}`$: energy between two positions with these choices (`pair_energy`)

**Variables**

- $`x_{ia} \in \{0, 1\}`$: 1 if position $`i`$ has choice $`a`$ (`choose`)
- $`y_{iajb} \ge 0`$ for $`(i, a, j, b) \in F`$: 1 if both positions have these choices (`both`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i} \sum_{a \in A_i} e_{ia} x_{ia} + \sum_{(i,a,j,b) \in F} q_{iajb} y_{iajb} \\
\text{s.t.} \quad & \sum_{a \in A_i} x_{ia} = 1 && \forall i \\
& \sum_{b : (i,a,j,b) \in F} y_{iajb} = x_{ia} && \forall (i, j) \in P,\ a \in A_i \\
& \sum_{a : (i,a,j,b) \in F} y_{iajb} = x_{jb} && \forall (i, j) \in P,\ b \in A_j
\end{aligned}
```

The constraints say, in order:

1. Each position has one choice.
2. For each pair of positions, the first one has the same choice in $`y`$ as in $`x`$.
3. So does the second one.

If $`x`$ is 0 or 1, then $`y`$ is too. So $`y`$ doesn't need to be binary. If two choices don't fit together, they have no $`y`$, and then the constraints forbid them.

This is a quadratic problem that is made linear. The constraints 2 and 3 are stronger than the usual $`y_{iajb} \ge x_{ia} + x_{jb} - 1`$, and the solver needs almost no branching.

## Run it

```bash
uv run python miplib/protein_design/gamspy_model.py                               # 1PGB.11p.9aa.usingEref_self
uv run python miplib/protein_design/gamspy_model.py 1HZ5.12p.9aa.usingEref_self
```

The code downloads the instances when they are first used, because each file has more than 3 MB. All of them need a full license.

A name such as `1PGB.11p.9aa` has the protein in the Protein Data Bank and the number of open positions. The files with `_self_x` have almost the same choices, but with larger numbers for the energy.

## Results

CPLEX proved these results. The energies in the files are integers without a unit.

| Instance | Positions | Variables | Constraints | Energy | Reference value | Type |
|---|---|---|---|---|---|---|
| `1PGB.11p.9aa.usingEref_self` (`proteindesign121pgb11p9`) | 11 | 82,441 | 4,391 | 1,209 | 1,209 [2] | Published |
| `1HZ5.12p.9aa.usingEref_self` (`proteindesign121hz512p9`) | 12 | 78,269 | 4,709 | 1,473 | 1,473 [2] | Published |
| `2TRX.11p.8aa.usingEref_self` (`proteindesign122trx11p8`) | 11 | 74,885 | 4,111 | 1,747 | 1,747 [2] | Published |

The models in MIPLIB also have variables for choices that don't fit together, so they are larger.

## Source

- **Problem and data:** the problem `proteindesign12` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/proteindesign12) [3], with an MIT license. [instances.csv](instances.csv) lists the eight smaller instances. There are five more, with files of 9 to 65 MB.

References:

1. D. Allouche, I. André, S. Barbe, J. Davies, S. de Givry, G. Katsirelos, B. O'Sullivan, S. Prestwich, T. Schiex and S. Traoré, "Computational protein design as an optimization problem", *Artificial Intelligence* 212 (2014), pp. 59-79.
2. MIPLIB 2017, instances [`proteindesign121pgb11p9`](https://miplib.zib.de/instance_details_proteindesign121pgb11p9.html), [`proteindesign121hz512p9`](https://miplib.zib.de/instance_details_proteindesign121hz512p9.html) and [`proteindesign122trx11p8`](https://miplib.zib.de/instance_details_proteindesign122trx11p8.html).
3. S. de Givry, model `wcsp` in the problem `proteindesign12` of the MiniZinc benchmarks.
