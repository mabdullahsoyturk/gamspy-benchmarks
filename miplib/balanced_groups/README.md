# Balanced groups

People have some attributes, such as a place and an area of work. Split them into groups of nearly equal size, so that the members of a group have as little in common as possible.

R. Fourer submitted this problem to MIPLIB [1].

## Formulation

The overlap of a person is the number of equal attributes with each other member of the group. The sum of all overlaps counts each pair twice.

**Sets**

- $`G`$: groups
- $`T`$: types of people. People with the same attributes have the same type.
- $`A`$: attributes
- $`V_a`$: values of attribute $`a`$ (`possible` in the code)
- $`T_{av} \subseteq T`$: types with the value $`v`$ of attribute $`a`$ (`has`)
- $`K = \{1, \dots, K_{max}\}`$: number of others in a group. $`K_{max}`$ is the size of the smaller groups.

**Parameters**

- $`n_t`$: number of people of the type (`number`)
- $`s_g`$: size of the group (`group_size`). All groups have the same size, but the last ones have one person more if the number of people is not a multiple of the number of groups.

**Variables**

- $`x_{gt} \in \{0, \dots, n_t\}`$: number of people of this type in the group (`assign`)
- $`p_{gav} \ge 0`$: number of pairs in the group that both have the value $`v`$ of attribute $`a`$ (`pairs`)

**Model**

```math
\begin{aligned}
\min \quad & 2 \sum_{g \in G} \sum_{a \in A} \sum_{v \in V_a} p_{gav} \\
\text{s.t.} \quad & \sum_{g \in G} x_{gt} = n_t && \forall t \\
& \sum_{t \in T} x_{gt} = s_g && \forall g \\
& p_{gav} \ge k \sum_{t \in T_{av}} x_{gt} - \frac{k (k + 1)}{2} && \forall g, a, v, k
\end{aligned}
```

The constraints say, in order:

1. Everyone is in a group.
2. The groups have the right sizes.
3. Among $`m`$ people with the same value, there are $`m (m - 1) / 2`$ pairs. This is the largest of the values $`k m - k (k + 1) / 2`$, which are linear in $`m`$.

The model in MIPLIB has a variable for each person and group, and one for the overlap of each person. It has $`o_i \ge c_{ij} - s (1 - x_{ij})`$, where $`c_{ij}`$ is what person $`i`$ has in common with group $`j`$, and $`s`$ is the size of the smaller groups. This $`s`$ is too small to switch the constraint off, because $`c_{ij}`$ can be up to four times the size of the group. So a person can also have costs for another group. The optimal value is still the same for both instances.

## Run it

```bash
uv run python miplib/balanced_groups/gamspy_model.py                # assign1-5-8
uv run python miplib/balanced_groups/gamspy_model.py assign1-10-4
```

A name has the number of groups and the sample. With a sample of 8, only every eighth person is used. Other numbers work too. Both instances fit the demo license.

## Results

CPLEX proved both results.

| Instance | People | Groups | Variables | Constraints | Overlap | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `assign1-5-8` | 26 | 5 | 155 | 372 | 212 | 212 [1] | Published |
| `assign1-10-4` | 52 | 10 | 400 | 834 | 422 | 422 [1] | Published |

MIPLIB lists `assign1-10-4` as open, with 422 as the best known value. The model here proves that no groups have a smaller overlap. There is also a proof without a solver: a value has the fewest pairs if the people who have it are spread evenly over the groups. For the four attributes, this gives an overlap of at least 64 + 76 + 90 + 192 = 422. For `assign1-5-8`, it gives 28 + 38 + 54 + 92 = 212. The objective of the model in MIPLIB is never smaller than the overlap, so 422 is the optimal value there too.

## Source

- **Problem:** the [submission of R. Fourer to MIPLIB 2010](https://miplib2010.zib.de/contrib/submission2010/Robert_Fourer/). It states no license.
- **Data:** [people.csv](data/people.csv) has the attributes from this submission. The people have numbers there instead of initials. Both instances use this file, so there is no `instances.csv`.

References:

1. MIPLIB 2017, instances [`assign1-5-8`](https://miplib.zib.de/instance_details_assign1-5-8.html) and [`assign1-10-4`](https://miplib.zib.de/instance_details_assign1-10-4.html).
