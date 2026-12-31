# Golomb ruler

A Golomb ruler has marks at integer positions, and all distances between two marks are different. Find the shortest ruler with a given number of marks. For example, 0, 1, 4, 6 is the shortest one with four marks.

The instance in MIPLIB comes from the MiniZinc Challenge [1, 2]. It has three rulers that don't depend on each other, with 4, 9 and 10 marks, and only the length of the one with 9 marks is minimized. The other two only make the instance larger, so they are left out here.

## Formulation

**Sets**

- $`I = \{1, \dots, n\}`$: marks, from left to right
- $`V = \{1, \dots, L\}`$: distances, where $`L`$ is the length of a simple ruler
- $`V_{ij} \subseteq V`$ for $`i < j`$: possible distances between the marks $`i`$ and $`j`$ (`can` in the code)

**Variables**

- $`p_i \ge 0`$: position of the mark (`position`), with $`p_1 = 0`$
- $`x_{ijv} \in \{0, 1\}`$ for $`i < j`$, $`v \in V_{ij}`$: 1 if the marks have the distance $`v`$ (`is_distance`)

**Model**

```math
\begin{aligned}
\min \quad & p_n - p_1 \\
\text{s.t.} \quad & \sum_{v \in V_{ij}} x_{ijv} = 1 && \forall i < j \\
& p_j - p_i = \sum_{v \in V_{ij}} v \, x_{ijv} && \forall i < j \\
& \sum_{i < j : v \in V_{ij}} x_{ijv} \le 1 && \forall v \\
& p_2 - p_1 + 1 \le p_n - p_{n-1}
\end{aligned}
```

The constraints say, in order:

1. Each two marks have one distance.
2. The distance is the difference of the positions.
3. No distance appears twice.
4. The first gap is shorter than the last one. Without this, each ruler could also be turned around.

**Possible distances**

A simple ruler starts at 0 and always adds the first position that gives only new distances. The shortest ruler isn't longer than this one, so $`L`$ is its length.

There are $`g = j - i`$ gaps between the marks $`i`$ and $`j`$, and $`h = n - 1 - g`$ other gaps. All gaps are different, so $`g`$ gaps have at least the length $`1 + 2 + \dots + g`$. This gives

```math
V_{ij} = \left\{ v \in V : \frac{g (g + 1)}{2} \le v \le L - \frac{h (h + 1)}{2} \right\}
```

## Run it

```bash
uv run python miplib/golomb_ruler/gamspy_model.py       # 7 marks
uv run python miplib/golomb_ruler/gamspy_model.py 9
```

Both fit the demo license.

## Results

CPLEX proved all these results.

| Marks | Variables | Constraints | Length | Reference value | Type |
|---|---|---|---|---|---|
| 5 | 65 | 33 | 11 | 11 | Computed |
| 7 | 357 | 73 | 25 | 25 | Computed |
| 8 | 736 | 101 | 34 | 34 | Proven |
| 9 (`ghoulomb4-9-10i`) | 1,509 | 138 | 44 | 44 [1] | Published |

The computed values come from trying all rulers.

## Source

- **Problem:** the model `ghoulomb` of the MiniZinc Challenge [2]. The benchmarks have an MIT license. The number of marks is the only data, so there is no `instances.csv`.

References:

1. MIPLIB 2017, instance [`ghoulomb4-9-10i`](https://miplib.zib.de/instance_details_ghoulomb4-9-10i.html).
2. MiniZinc Challenge, model [`ghoulomb`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/ghoulomb).
