# Pattern set mining

There are positive and negative examples, and each example has some features. A pattern is a set of features, and it covers all examples that have all of them. Find a pattern that covers many positive and few negative examples: the first number minus the second one must be as large as possible.

There can also be more than one pattern. Then an example is covered if at least one of them covers it. T. Guns, S. Nijssen and G. Tack submitted this problem to the MiniZinc Challenge, and MIPLIB has some instances with one pattern [1, 2].

## Formulation

**Sets**

- $`K`$: patterns
- $`I`$: features
- $`P, N`$: positive and negative examples
- $`M_e \subseteq I`$: features that example $`e`$ doesn't have (`missing` in the code)

**Variables**

- $`x_{ki} \in \{0, 1\}`$: 1 if the pattern has the feature (`choose`)
- $`y_{ke} \in \{0, 1\}`$: 1 if the pattern covers the example (`match`)
- $`z_e \in \{0, 1\}`$: 1 if some pattern covers the example (`covered`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{e \in P} z_e - \sum_{e \in N} z_e \\
\text{s.t.} \quad & \sum_{i \in M_e} x_{ki} \le |M_e| (1 - y_{ke}) && \forall k, e \in P \\
& y_{ke} + \sum_{i \in M_e} x_{ki} \ge 1 && \forall k, e \in N \\
& z_e \le \sum_{k \in K} y_{ke} && \forall e \in P \\
& z_e \ge y_{ke} && \forall k, e \in N
\end{aligned}
```

The constraints say, in order:

1. A pattern only covers a positive example that has all its features.
2. A pattern covers a negative example that has all its features.
3. A positive example only counts if a pattern covers it.
4. A negative example counts if a pattern covers it.

The model in the MiniZinc benchmarks also wants each pattern to have all features that its positive examples have in common. This doesn't change the best value: more features can only remove negative examples.

## Run it

```bash
uv run python miplib/pattern_set_mining/gamspy_model.py                   # hepatitis-k2
uv run python miplib/pattern_set_mining/gamspy_model.py hepatitis-k2 2    # two patterns
uv run python miplib/pattern_set_mining/gamspy_model.py hypothyroid-k1
```

The number of patterns is 1 if none is given. The names of the files end with the number that the MiniZinc Challenge used. The instance `hepatitis-k2` fits the demo license. The code downloads the others when they are first used.

## Results

CPLEX proved the first three results. For the last two, it had a time limit of 10 minutes.

| Instance | Positive examples | Negative examples | Features | Variables | Constraints | Value | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `hepatitis-k2`, one pattern | 110 | 26 | 68 | 340 | 272 | 91 | 91 | Proven |
| `anneal-k1` | 624 | 187 | 92 | 1,713 | 1,622 | 494 | 494 | Proven |
| `hypothyroid-k1` | 2,969 | 277 | 88 | 6,577 | 6,492 | 2,851 | 2,851 [1] | Published |
| `splice-1-k1` (`splice1k1`) | 1,655 | 1,534 | 287 | 6,665 | 6,378 | 394 | 394 [1] | Published |
| `mushroom-k1` (`k1mushroom`) | 4,208 | 3,915 | 119 | 16,364 | 16,246 | 3,288 | 3,288 [1] | Published |

MIPLIB writes the values as negative numbers, because it only minimizes. The upper bounds of CPLEX for the last two are 1,636 and 4,067.

## Source

- **Problem and data:** the problem `pattern-set-mining` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/pattern-set-mining) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists some of its instances.

References:

1. MIPLIB 2017, instances [`hypothyroid-k1`](https://miplib.zib.de/instance_details_hypothyroid-k1.html), [`splice1k1`](https://miplib.zib.de/instance_details_splice1k1.html) and [`k1mushroom`](https://miplib.zib.de/instance_details_k1mushroom.html).
2. T. Guns, S. Nijssen, and L. De Raedt, "Itemset mining: A constraint programming perspective", *Artificial Intelligence*, vol. 175, no. 12-13, pp. 1951-1983, 2011. [doi:10.1016/j.artint.2011.05.002](https://doi.org/10.1016/j.artint.2011.05.002)
