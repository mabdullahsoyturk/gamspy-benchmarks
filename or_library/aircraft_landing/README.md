# Aircraft landing

Several planes want to land. Each plane has a time window and a target time. Landing before or after the target has a cost. After a plane has landed, the next plane on the same runway has to wait for some time, which depends on both planes. Choose a runway and a landing time for each plane, so that the total cost is as low as possible.

## Formulation

**Sets**

- $`i, j \in I`$: planes
- $`r \in R`$: runways

**Parameters**

- $`E_i`$, $`T_i`$, $`L_i`$: earliest, target and latest landing time of plane $`i`$ (`earliest`, `target` and `latest` in the code)
- $`g_i`$, $`h_i`$: cost for each unit of time that plane $`i`$ lands before or after its target (`early_penalty` and `late_penalty` in the code)
- $`S_{ij}`$: time that must pass from the landing of plane $`i`$ to that of plane $`j`$, if they use the same runway (`separation` in the code)
- $`M_{ij} = L_i + S_{ij} - E_j`$: a number that is large enough to switch off a constraint

**Variables**

- $`t_i \in [E_i, L_i]`$: landing time of plane $`i`$ (`time` in the code)
- $`\alpha_i, \beta_i \ge 0`$: how long plane $`i`$ lands before or after its target (`early` and `late` in the code)
- $`b_{ij} \in \{0, 1\}`$: 1 if plane $`i`$ lands before plane $`j`$ (`before` in the code)
- $`y_{ir} \in \{0, 1\}`$: 1 if plane $`i`$ lands on runway $`r`$ (`use` in the code)
- $`z_{ij} \in \{0, 1\}`$: 1 if the planes $`i`$ and $`j`$ land on the same runway (`same` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} (g_i \alpha_i + h_i \beta_i) \\
\text{s.t.} \quad & t_i = T_i - \alpha_i + \beta_i && \forall i \in I \\
& \sum_{r \in R} y_{ir} = 1 && \forall i \in I \\
& b_{ij} + b_{ji} = 1 && \forall i < j \\
& z_{ij} \ge y_{ir} + y_{jr} - 1 && \forall i \ne j,\ r \in R \\
& t_j \ge t_i + S_{ij} z_{ij} - M_{ij} (1 - b_{ij}) && \forall i \ne j \\
& E_i \le t_i \le L_i,\ \alpha_i, \beta_i \ge 0 && \forall i \in I \\
& b_{ij}, y_{ir}, z_{ij} \in \{0, 1\}
\end{aligned}
```

The last inequality separates the planes. If plane $`i`$ lands before plane $`j`$, then $`j`$ doesn't land before $`i`$. If they use the same runway, $`j`$ lands at least $`S_{ij}`$ later. If $`i`$ doesn't land before $`j`$, the last term is so large that nothing is required.

## Run it

```bash
uv run python or_library/aircraft_landing/gamspy_model.py              # airland1-1
uv run python or_library/aircraft_landing/gamspy_model.py airland4-3
```

Both fit the demo license.

[instances.csv](instances.csv) lists 13 files with 10 to 500 planes. The number of runways isn't part of the files, so add it to the name: `airland4-3` is the file `airland4` with three runways. The files also contain the time when each plane appears, and a freeze time. They are for a version of the problem where not all planes are known from the start.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem in this table to proven optimality.

| Problem | Planes | Runways | Variables | Constraints | Total cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `airland1-1` | 10 | 1 | 220 | 245 | 700 | 700 [1] | Published |
| `airland1-2` | 10 | 2 | 230 | 335 | 90 | 90 [1] | Published |
| `airland2-1` | 15 | 1 | 480 | 555 | 1,480 | 1,480 [1] | Published |
| `airland3-1` | 20 | 1 | 840 | 990 | 820 | 820 [1] | Published |
| `airland4-1` | 20 | 1 | 840 | 990 | 2,520 | 2,520 [1] | Published |
| `airland4-3` | 20 | 3 | 880 | 1,750 | 130 | 130 [1] | Published |
| `airland6-1` | 30 | 1 | 1,860 | 2,235 | 24,442 | 24,442 [1] | Published |
| `airland8-1` | 50 | 1 | 5,100 | 6,225 | 1,950 | 1,950 [1] | Published |
| `airland9-3` | 100 | 3 | 20,400 | 44,750 | 75.75 | 75.75 [1] | Published |

Larger problems with one runway can be much harder. For `airland9-1`, CPLEX stopped at a 30-minute limit with a total cost of 5,611.70 and a lower bound of 4,038.86. That is a gap of 28%. This model has 20,200 variables and 24,950 constraints. The best value that [1] lists for this problem is also 5,611.70.

## Source

- **Instances:** [OR-Library, aircraft landing](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/airlandinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin and formulation:** J. E. Beasley, M. Krishnamoorthy, Y. M. Sharaiha and D. Abramson, ["Scheduling Aircraft Landings—The Static Case"](https://doi.org/10.1287/trsc.34.2.180.12302), *Transportation Science* 34(2) (2000), 180–197.

References:

1. A. Awasthi, O. Kramer and J. Lässig, ["Aircraft Landing Problem: Efficient Algorithm for a Given Landing Sequence"](https://arxiv.org/abs/1311.2880) (2013). Table 1 has the optimal values for up to 50 planes, and Table 2 the best known values for larger problems.
