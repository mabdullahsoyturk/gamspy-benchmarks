# Electrons on a sphere

Electrons repel each other. Place a number of them on a sphere so that their potential energy is as small as possible.

This is problem 2 of the COPS collection [1]. It is known as the Thomson problem, after J. J. Thomson's model of the atom.

## Formulation

The sphere has radius 1 and its center at the origin. Two electrons at a distance $`d`$ add $`1/d`$ to the energy.

**Sets**

- $`i, j \in I`$: electrons, numbered from 1
- $`a \in A`$: axes $`x`$, $`y`$ and $`z`$

**Variables**

- $`p_{ia}`$: coordinate of electron $`i`$ on axis $`a`$ (`position` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i < j} \left( \sum_{a \in A} (p_{ia} - p_{ja})^2 \right)^{-1/2} \\
\text{s.t.} \quad & \sum_{a \in A} p_{ia}^2 = 1 && \forall i \in I
\end{aligned}
```

The model is nonlinear and not convex, and the solver looks for a local optimum. The number of local optima grows quickly with the number of electrons [1], so the starting point matters. The solver starts from points on a spiral that runs from pole to pole and spreads the electrons evenly.

A solution can be turned in any direction without changing its energy, so the coordinates that the solver returns are only one of many equal answers.

## Run it

```bash
uv run python cops/electrons_on_a_sphere/gamspy_model.py        # 50 electrons
uv run python cops/electrons_on_a_sphere/gamspy_model.py 100
```

All sizes below fit the demo license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Electrons | Variables | Constraints | Energy | Reference value | Type |
|---|---|---|---|---|---|
| 12 | 36 | 12 | 49.1653 | 49.1653 [2] | Published |
| 25 | 75 | 25 | 243.813 | 243.813 [2] | Published |
| 50 | 150 | 50 | 1,055.18 | 1,055.18 [1, 2] | Published |
| 100 | 300 | 100 | 4,448.35 | 4,448.35 [2] | Published |
| 200 | 600 | 200 | 18,439.1 | 18,438.9 [1] | Published |

- **Up to 100 electrons:** the energies are the lowest known ones [2], also in the digits that the table leaves out. For 100 electrons, the best energy in the COPS report is a little higher, at 4,448.41.
- **200 electrons:** the best known energy is 18,438.84 [2]. The solver stopped at a local optimum that is about 0.001% higher.

The best shape has only been proven for a few numbers of electrons. The tests check some that are easy to compute: opposite poles for 2 electrons, a triangle for 3, a tetrahedron for 4 and an octahedron for 6.

## Source

- **Problem:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 2 and Table 2.2.
2. D. J. Wales and S. Ulker, [Global minima for the Thomson problem](https://www-wales.ch.cam.ac.uk/~wales/CCD/Thomson/table.html), Cambridge Cluster Database, from "Structure and dynamics of spherical crystals characterized for the Thomson problem", *Physical Review B* 74 (2006), 212101.
