# Molecular clusters

Atoms attract each other, but push each other away when they come too close. Place some atoms in space so that their total energy is as low as possible.

These are the instances `ex8_6_1` and `ex8_6_2` of MINLPLib [1], with 10 atoms. The model works for any number of atoms.

## Formulation

**Set**

- $`i, j \in I`$: atoms

**Variables**

- $`p_i \in [-5, 5]^3`$: place of the atom (`place` in the code)
- $`d_{ij} \ge 0.1`$: distance of two atoms (`distance`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i < j} V(d_{ij}) \\
\text{s.t.} \quad & d_{ij}^2 = \lVert p_i - p_j \rVert^2 && \forall i < j \\
& p_1 = (0, 0, 0),\quad p_{2y} = p_{2z} = 0,\quad p_{3z} = 0
\end{aligned}
```

The function $`V`$ is the energy of a pair. There are two versions:

- **Lennard-Jones** (`ex8_6_1`): $`V(d) = d^{-12} - 2 d^{-6}`$
- **Morse** (`ex8_6_2`): $`V(d) = \left( 1 - e^{3 (1 - d)} \right)^2 - 1`$

Both have their least value of -1 at a distance of 1. So the best for each atom would be to have all others at this distance, but in space only four atoms can do this.

The constraints say, in order:

1. This is the definition of the distance.
2. The first atom is in the origin, the second one on the x-axis and the third one in the xy-plane. The energy doesn't change if the whole cluster moves or turns, so this doesn't exclude any cluster.

The least distance keeps the Lennard-Jones energy finite. The model has very many local optima. So the code solves it from 100 random starts and keeps the best solution.

## Run it

```bash
uv run python minlplib/molecular_clusters/gamspy_model.py            # 10 atoms, Lennard-Jones
uv run python minlplib/molecular_clusters/gamspy_model.py 10 morse
```

Both fit the demo license. The only data is the number of atoms, so there is no `instances.csv` and no data loader.

## Results

The solver is CONOPT, GAMSPy's default for this model.

| Instance | Atoms | Energy function | Variables | Constraints | Energy | Reference value | Type |
|---|---|---|---|---|---|---|---|
| | 7 | Lennard-Jones | 42 | 21 | -16.505384 | -16.505384 [2] | Published |
| `ex8_6_1` | 10 | Lennard-Jones | 75 | 45 | -28.422532 | -28.422532 [1, 2] | Published |
| | 7 | Morse | 42 | 21 | -17.552961 | -17.552961 [2] | Published |
| `ex8_6_2` | 10 | Morse | 75 | 45 | -31.888630 | -31.888630 [1, 2] | Published |

MINLPLib has fewer variables for `ex8_6_2`, because the distances are not variables there. The references are the best known values. MINLPLib has no lower bound that is close to them, so they are not proven there. With 10 atoms, about one of ten starts ends in the best Lennard-Jones cluster, and two of three in the best Morse cluster.

## Source

- **Problem:** chapter 8 of the handbook [3], with the test problems [`ex8.6.1`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.6.1.gms) and [`ex8.6.2`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.6.2.gms) in the Internet Archive. They state no license. Only the energy functions and the limits for the places are used here. We had no access to the handbook, so the problem definition is the description and the equations in these files.

References:

1. MINLPLib, instances [`ex8_6_1`](https://www.minlplib.org/ex8_6_1.html) and [`ex8_6_2`](https://www.minlplib.org/ex8_6_2.html).
2. The Cambridge Energy Landscape Database, tables of [Lennard-Jones clusters](https://www-wales.ch.cam.ac.uk/~jon/structures/LJ/tables.150.html) and [Morse clusters](https://www-wales.ch.cam.ac.uk/~jon/structures/Morse/tables.html).
3. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
