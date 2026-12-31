# Single-row facility layout

Departments of different lengths stand next to each other on a line. There is traffic between each pair of departments. Order the departments so that the traffic has the shortest way, measured from center to center.

These are the instances `faclay` of MINLPLib [1], which are from the POLIP collection [2]. The traffic is from the instances `nug20` and `nug30` of the quadratic assignment problem by Nugent, Vollmann and Ruml [6], and from `nug25`, which is `nug30` without five of its facilities. Heragu and Kusiak [3] and Anjos and Vannelli [4] made layout problems from them.

## Formulation

**Sets**

- $`I`$: departments

**Parameters**

- $`\ell_i`$: length of a department (`length` in the code)
- $`w_{ij}`$: traffic between two departments (`weight`)

**Variables**

- $`b_{ijd} \in \{0, 1\}`$, for $`i < j`$: 1 if department $`d`$ is between departments $`i`$ and $`j`$ (`between`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i < j} w_{ij} \left( \frac{\ell_i + \ell_j}{2} + \sum_{d \ne i, j} \ell_d b_{ijd} \right) \\
\text{s.t.} \quad & b_{ijk} + b_{ikj} + b_{jki} = 1 && \forall i < j < k \\
& b_{ijd} \le b_{ikd} + b_{jkd} && \forall i < j < k,\ d \ne i, j, k \\
& b_{ikd} \le b_{ijd} + b_{jkd} && \forall i < j < k,\ d \ne i, j, k \\
& b_{jkd} \le b_{ijd} + b_{ikd} && \forall i < j < k,\ d \ne i, j, k \\
& b_{ijd} + b_{ikd} + b_{jkd} \le 2 && \forall i < j < k,\ d \ne i, j, k
\end{aligned}
```

The distance of two departments is half of their lengths and the full length of all departments between them. The constraints say:

1. One of three departments is between the other two.
2. Each department $`d`$ splits the others into two sides, and it is between two of them if they are on different sides. Among three others, this holds for none or for two of the three pairs. For whole numbers, the last constraint follows from the others.

MINLPLib has a model with the order of each pair and products of these variables. The model here follows Amaral [5]. It is linear and much stronger. For all instances below, the linear relaxation already gives an order, so the solver needs no branching.

## Run it

```bash
uv run python minlplib/single_row_layout/gamspy_model.py            # faclay20h
uv run python minlplib/single_row_layout/gamspy_model.py faclay25
```

All instances need a full license.

There is no `instances.csv`. The data is in [data/lengths.csv](data/lengths.csv) and [data/weights.csv](data/weights.csv).

## Results

GAMSPy's default solver, CPLEX, proved that all these solutions are optimal.

| Instance | Departments | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `faclay20h` | 20 | 3,420 | 78,660 | 15,549 | 15,549 [1] | Published |
| `faclay25` | 25 | 6,900 | 204,700 | 4,618 | 4,618 [1] | Published |
| `faclay30` | 30 | 12,180 | 442,540 | 8,247 | 8,247 [1] | Published |

For `faclay30`, MINLPLib only lists a lower bound of 7,829. The largest instance there has 80 departments.

## Source

- **Problem:** Amaral [5] and the description on POLIP [2].
- **Data:** the instances [`HeKu_1991_20dept_set1`](https://polip.zib.de/quadratic_linear_ordering/HeKu_1991_20dept_set1.php), [`AnVa_2008_25dept_set1`](https://polip.zib.de/quadratic_linear_ordering/AnVa_2008_25dept_set1.php) and [`AnVa_2008_30dept_set1`](https://polip.zib.de/quadratic_linear_ordering/AnVa_2008_30dept_set1.php) on POLIP, which states no license and took them from the FLP Database of the University of Waterloo. The weights are equal to those of `nug20`, `nug25` and `nug30` in [QAPLIB](https://coral.ise.lehigh.edu/data-sets/qaplib/). Only the lengths and weights are used here.

References:

1. MINLPLib, instances [`faclay20h`](https://www.minlplib.org/faclay20h.html), [`faclay25`](https://www.minlplib.org/faclay25.html) and [`faclay30`](https://www.minlplib.org/faclay30.html).
2. [POLIP, Library for Polynomially Constrained Mixed-Integer Programming](https://polip.zib.de/).
3. S. S. Heragu and A. Kusiak, "Efficient models for the facility layout problem", *European Journal of Operational Research* 53, 1 (1991), pages 1-13.
4. M. F. Anjos and A. Vannelli, "Computing Globally Optimal Solutions for Single-Row Layout Problems Using Semidefinite Programming and Cutting Planes", *INFORMS Journal on Computing* 20, 4 (2008), pages 611-617.
5. A. R. S. Amaral, "A new lower bound for the single row facility layout problem", *Discrete Applied Mathematics* 157, 1 (2009), pages 183-190.
6. C. E. Nugent, T. E. Vollmann and J. Ruml, "An Experimental Comparison of Techniques for the Assignment of Facilities to Locations", *Operations Research* 16, 1 (1968), pages 150-173.
