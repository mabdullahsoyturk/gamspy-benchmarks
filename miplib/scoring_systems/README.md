# Scoring systems

A scoring system is a simple way to put examples into two classes, for example patients with and without an illness. Multiply each feature by a small whole number of points, add everything and a start value, and look at the sign of the sum. Find the points that give few errors and use few features.

B. Ustun and C. Rudin call this method SLIM, and B. Ustun submitted some instances to MIPLIB [1, 2].

## Formulation

**Sets**

- $`E`$: different examples. Equal examples are only in the model once.
- $`F`$: features

**Parameters**

- $`x_{ef}`$: value of the feature, a whole number
- $`l_e \in \{-1, 1\}`$: class of the example (`label` in the code). The code has $`l_e x_{ef}`$ as one parameter.
- $`w_e`$: number of equal examples (`weight`)
- $`P = 10`$: largest number of points (`max_points`)
- $`S = 100`$: largest start value (`max_start`)
- $`c`$: price of a feature, measured in errors (`price`)
- $`c'`$: price of a point (`point_price`). It is $`c / (2 (P |F| + S))`$, so all points together cost less than one feature.
- $`m`$: largest number of features (`max_features`)
- $`M_e`$: largest possible score of the example (`most`). It is $`S`$, plus $`P`$ times the sum of the $`m`$ largest values $`|x_{ef}|`$.

**Variables**

- $`p_f \in \{-P, \dots, P\}`$: points of the feature (`points`)
- $`s \in \{-S, \dots, S\}`$: start value (`start`)
- $`a_f \in [0, P]`$: points without the sign (`size`)
- $`u_f \in \{0, 1\}`$: 1 if the feature is used (`use`)
- $`z_e \in \{0, 1\}`$: 1 if the class is wrong (`error`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{e \in E} w_e z_e + c \sum_{f \in F} u_f + c' \sum_{f \in F} a_f \\
\text{s.t.} \quad & l_e \Bigl( \sum_{f \in F} x_{ef} p_f + s \Bigr) \ge 1 - (M_e + 1) z_e && \forall e \\
& a_f \ge p_f && \forall f \\
& a_f \ge -p_f && \forall f \\
& a_f \le P u_f && \forall f \\
& \sum_{f \in F} u_f \le m
\end{aligned}
```

The constraints say, in order:

1. The score has the sign of the class, or there is an error. A score of 0 is always an error. All numbers are whole numbers, so a right score is at least 1 away from 0.
2. The points without the sign are at least as large as the points.
3. The same if the points are negative.
4. Only used features have points.
5. There are not too many features.

## Run it

```bash
uv run python miplib/scoring_systems/gamspy_model.py                         # breastcancer-regularized
uv run python miplib/scoring_systems/gamspy_model.py breastcancer-best
```

A name has the data and the kind of problem:

- `regularized`: a feature costs as much as errors for 1% of all examples.
- `best`: all features together cost less than one error.
- `max_5_features`: like `best`, but with at most five features.

The instances of `breastcancer` fit the demo license. The code downloads the data of `mushroom` when it is first used.

## Results

CPLEX proved both results.

| Instance | Examples | Different examples | Features | Variables | Constraints | Objective value | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `breastcancer-regularized` | 683 | 449 | 9 | 477 | 477 | 35.7678 | 35.7678 [1] | Published |
| `mushroom-best` | 8,124 | 8,124 | 113 | 8,464 | 8,464 | 0.0553338 | 0.0553338 [1] | Published |

The best scoring system for `breastcancer-regularized` has two features and 22 errors. It says that a tumor is malignant if four times the uniformity of the cell size plus two times the bare nuclei is more than 17. For `mushroom-best`, seven features are enough to have no errors.

## Source

- **Problem and data:** the [submission of B. Ustun](https://github.com/ustunb/miplib2017-slim), with a [BSD 3-Clause license](DATA_LICENSE). The data is from the [UCI Machine Learning Repository](https://archive.ics.uci.edu/): [Breast Cancer Wisconsin (Original)](https://archive.ics.uci.edu/dataset/15/breast+cancer+wisconsin+original) by W. Wolberg, with the license [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and [Mushroom](https://archive.ics.uci.edu/dataset/73/mushroom). [instances.csv](instances.csv) has the links to both files. In the data of `breastcancer`, the first column is called "Benign", but a 1 stands for a malignant tumor.

References:

1. MIPLIB 2017, instances [`breastcancer-regularized`](https://miplib.zib.de/instance_details_breastcancer-regularized.html) and [`mushroom-best`](https://miplib.zib.de/instance_details_mushroom-best.html).
2. B. Ustun and C. Rudin, "Supersparse linear integer models for optimized medical scoring systems", *Machine Learning*, vol. 102, no. 3, pp. 349-391, 2016. [doi:10.1007/s10994-015-5528-6](https://doi.org/10.1007/s10994-015-5528-6)
