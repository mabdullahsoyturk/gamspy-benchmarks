# Crystal structure from X-ray data

X-rays that go through a crystal make a pattern of points, the reflections. The strength of each reflection depends on the places of the atoms. Put the atoms of a molecule on the points of a grid, so that the computed reflections fit the measured ones as well as possible.

This is the instance `densitymod` of MINLPLib [1].

## Formulation

**Sets**

- $`j \in J`$: points of the grid
- $`k \in K`$: elements (carbon, nitrogen, oxygen)
- $`r \in R`$: reflections

**Parameters**

- $`z_k`$: electrons of an element (`electrons`)
- $`n_k`$: number of atoms of an element (`atoms`)
- $`s_r > 0`$: measured strength of a reflection (`amplitude`)
- $`g_{jr}`$: what an electron at a point adds to a reflection (`wave`). It is a cosine that depends on the point, divided by $`\sqrt{4 \sum_k n_k z_k^2}`$. The crystal has 4 copies of each atom that we place.
- $`\sigma_r \in \{-1, 1\}`$: sign of a reflection (`sign_`)

**Variables**

- $`x_{jk} \in \{0, 1\}`$: 1 if an atom of the element is at the point (`place`)
- $`e_r \ge 0`$: error of a reflection (`error`)

**Model**

The measurement gives the strength of a reflection, but not its sign. So the real objective has an absolute value inside another one:

```math
\min \ \frac{1}{\sum_r s_r} \sum_{r} \Big| \Big| \sum_{j,k} z_k g_{jr} x_{jk} \Big| - s_r \Big|
```

We first find signs with the simple method below. With fixed signs, the model is linear:

```math
\begin{aligned}
\min \quad & \frac{1}{\sum_r s_r} \sum_{r} e_r \\
\text{s.t.} \quad & e_r \ge s_r - \sigma_r \sum_{j,k} z_k g_{jr} x_{jk} && \forall r \in R \\
& e_r \ge \sigma_r \sum_{j,k} z_k g_{jr} x_{jk} - s_r && \forall r \in R \\
& \sum_k x_{jk} \le 1 && \forall j \in J \\
& \sum_j x_{jk} \le n_k && \forall k \in K
\end{aligned}
```

A solution of this model has at most this error in the real objective too.

**Signs.** The method starts with the sign +1 for all reflections. The signs and the strengths give a map that shows where the electrons are. The method puts the atoms on the best points of this map, with the heaviest atoms on the very best ones. It computes the signs for these atoms, and starts again until nothing changes.

The source has a binary variable for each single atom, so it has 23,424 of them. But atoms of the same element are equal. We only choose the element at each point, which needs 1,152.

## Run it

```bash
uv run python minlplib/crystal_structure/gamspy_model.py
```

It fits the demo license. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

| Instance | Atoms | Points | Reflections | Variables | Constraints | Error | Reference | Type |
|---|---|---|---|---|---|---|---|---|
| `densitymod` | 61 | 384 | 105 | 1,257 | 597 | 0.0714 | at most 0.0871 [1] | Bounded |

**Our solution is better than the published ones.** The best value in MINLPLib is 0.0871, and the best one of the source is 0.0797 [2]. A test computes the error again from the places of the atoms, without the signs.

The solution isn't proven to be the best. For our signs, CPLEX shows that the error is at least 0.0348. Other signs could give a smaller error.

CPLEX can't solve the model to the end, so the code stops it after a fixed amount of work. CPLEX counts its own steps for this limit, so the result doesn't depend on the speed of the computer. Another version of CPLEX can give a slightly different value. The test uses less work than the script.

## Source

- **Problem and data:** Smith and Sahinidis [2]. The numbers are from their file `M1withinc.gms`, for a molecule with 53 carbon, 7 oxygen and 1 nitrogen atoms (without hydrogen). All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **More about the problem:** the PhD thesis of A. B. Smith, University of Illinois (2008). We had no access to it.

References:

1. MINLPLib, instance [`densitymod`](https://www.minlplib.org/densitymod.html).
2. A. B. Smith and N. V. Sahinidis, "Optimization model for density modification based on single-crystal X-ray diffraction data", [minlp.org, problem 32](https://www.minlp.org/library/problem/index.php?i=32).
