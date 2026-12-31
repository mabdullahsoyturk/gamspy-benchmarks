# Equitable partitioning

Split people into groups of the same size, so that the groups are as similar as possible. Each person has a value for a number of attributes, such as 1 for people who studied abroad and 0 for the others. Each attribute should be spread evenly over the groups. A typical use is to form student groups for a course.

## Formulation

**Sets**

- $`i \in I`$: people
- $`a \in A`$: attributes
- $`g \in G`$: groups

**Parameters**

- $`v_{ia}`$: value of attribute $`a`$ for person $`i`$ (`value` in the code)
- $`m_a = \frac{1}{|G|} \sum_{i \in I} v_{ia}`$: total value of attribute $`a`$ in an average group (`average` in the code)

**Variables**

- $`x_{ig} \in \{0, 1\}`$: 1 if person $`i`$ joins group $`g`$ (`join` in the code)
- $`p_{ag} \ge 0`$: how far group $`g`$ is above the average of attribute $`a`$ (`above` in the code)
- $`n_{ag} \ge 0`$: how far group $`g`$ is below the average of attribute $`a`$ (`below` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{a \in A} \sum_{g \in G} (p_{ag} + n_{ag}) \\
\text{s.t.} \quad & \sum_{g \in G} x_{ig} = 1 && \forall i \in I \\
& \left\lfloor \tfrac{|I|}{|G|} \right\rfloor \le \sum_{i \in I} x_{ig} \le \left\lceil \tfrac{|I|}{|G|} \right\rceil && \forall g \in G \\
& \sum_{i \in I} v_{ia} x_{ig} - m_a = p_{ag} - n_{ag} && \forall a \in A,\ g \in G \\
& x_{ig} \in \{0, 1\},\ p_{ag} \ge 0,\ n_{ag} \ge 0
\end{aligned}
```

The first constraint puts each person in one group. The second makes the group sizes differ by at most one person. In the code, it is split into `min_size` and `max_size`. The third measures the difference between a group and the average. Since the objective is minimized, at most one of $`p_{ag}`$ and $`n_{ag}`$ is above zero, so their sum is the size of the difference.

OR-Library asks for an even spread, but doesn't say how to measure it. This model adds up the differences from the average.

## Run it

```bash
uv run python or_library/equitable_partitioning/gamspy_model.py                # epprandom1, 8 groups
uv run python or_library/equitable_partitioning/gamspy_model.py eppstud93 7    # 7 groups
```

Both fit the demo license.

[instances.csv](instances.csv) lists all 12 instances. The files don't contain the number of groups, so it is the second argument. In `eppperf1` to `eppperf5`, the total of every attribute is a multiple of 8, and the results below show that 8 groups with equal totals exist. `eppstud93` has 49 people, so 7 groups have 7 people each. `eppresid` is different from the others: it has 151 people, 7 attributes and values up to 7.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality.

| Instance | People | Attributes | Groups | Variables | Constraints | Total difference | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `epprandom1` | 40 | 6 | 5 | 260 | 80 | 11.20 | 11.20 | Proven |
| `epprandom1` | 40 | 6 | 8 | 416 | 104 | 11.50 | 11.50 | Proven |
| `epprandom2` | 40 | 6 | 8 | 416 | 104 | 12.75 | 12.75 | Proven |
| `epprandom3` | 40 | 6 | 8 | 416 | 104 | 13.75 | 13.75 | Proven |
| `epprandom4` | 40 | 6 | 8 | 416 | 104 | 14.50 | 14.50 | Proven |
| `epprandom5` | 40 | 6 | 8 | 416 | 104 | 16.25 | 16.25 | Proven |
| `eppperf1` to `eppperf5` | 40 | 6 | 8 | 416 | 104 | 0.00 | 0.00 | Proven |
| `eppstud93` | 49 | 6 | 7 | 427 | 105 | 17.71 | 17.71 | Proven |

OR-Library doesn't list optimal values, but a short calculation confirms these results. If 26 people have an attribute and there are 8 groups, then the most even split is two groups with 4 of them and six groups with 3. Adding up the difference of the best split for each attribute gives a value that no partition can beat. In every row, the model reaches it. V. Deineko, F. O'Brien and T. Ridd [1] use the same idea and call such a solution perfect. They measure squared differences, but groups that reach the lowest value are optimal for both.

## Source

- **Instances:** [OR-Library, equitable partitioning](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/eppinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by F. A. O'Brien.
- **Origin of all files except `eppresid`:** J. Mingers and F. A. O'Brien, ["Creating Student Groups with Similar Characteristics: A Heuristic Approach"](https://doi.org/10.1016/0305-0483(95)00014-F), *Omega* 23 (1995), 313–321.
- **Origin of `eppresid`:** F. A. O'Brien and J. Mingers, ["A Heuristic Algorithm for the Equitable Partitioning Problem"](https://doi.org/10.1016/S0305-0483(96)00046-1), *Omega* 25 (1997), 215–223.

References:

1. V. Deineko, F. O'Brien and T. Ridd, ["Group Up to Learn Together: A System for Equitable Allocation of Students to Groups"](https://www.scitepress.org/PublishedPapers/2009/18454/18454.pdf), *International Conference on Computer Supported Education* (2009), sections 3.2 and 3.3.
