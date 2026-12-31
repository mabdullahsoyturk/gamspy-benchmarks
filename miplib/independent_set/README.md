# Maximum independent set in code graphs

Choose as many vertices of a graph as possible with no edge between them. In these graphs, the vertices are words of zeros and ones, and the chosen words are a code.

A word is sent, and errors on the way can turn it into other words. Two words have an edge if errors can turn both into the same word, because then the receiver can't know which one was sent. So in a code without edges, the receiver can always correct the errors.

N. J. A. Sloane collected most of these graphs as challenge problems [2], and T. Sorrell submitted some of them to MIPLIB [1].

## Formulation

**Sets**

- $`I`$: words, the vertices of the graph
- $`R`$: words that can be received
- $`I_r \subseteq I`$: words that can turn into $`r`$ (`can` in the code)

**Variables**

- $`x_i \in \{0, 1\}`$: 1 if the word is in the code

**Model**

```math
\begin{aligned}
\max \quad & \sum_{i \in I} x_i \\
\text{s.t.} \quad & \sum_{i \in I_r} x_i \le 1 && \forall r \in R
\end{aligned}
```

All words in $`I_r`$ have edges between each other, so the code can have only one of them. Each edge is in at least one of these groups, so one constraint for each edge isn't needed. That would also be a weaker model: all variables could be 0.5.

## Run it

```bash
uv run python miplib/independent_set/gamspy_model.py          # 1dc.64
uv run python miplib/independent_set/gamspy_model.py 1tc.512
```

A name has the kind of the errors and the number of words, which is any power of 2:

| Kind | Errors |
|---|---|
| `1dc` | one bit gets lost |
| `2dc` | two bits get lost |
| `1tc` | two neighboring bits change places |
| `1et` | the same, and the first and the last bit are neighbors too |
| `1zc` | one bit changes from 1 to 0 |

`cod105` has the words with 10 bits, and up to two bits change. So two words of the code differ in at least five bits. All instances with up to 1,024 words fit the demo license.

## Results

A result is proven if it is equal to the upper bound of CPLEX. The time limit was 5 minutes for `1zc.512`, and 15 minutes for `1tc.2048` and `2dc.1024`.

| Graph | Variables | Constraints | Words | Upper bound | Reference value | Type |
|---|---|---|---|---|---|---|
| `1dc.64` | 64 | 32 | 10 | 10 | 10 [2] | Published |
| `1et.512` | 512 | 512 | 100 | 100 | 100 [2] | Published |
| `1tc.512` | 512 | 512 | 110 | 110 | 110 [2] | Published |
| `1dc.512` | 512 | 256 | 52 | 52 | 52 [2] | Published |
| `1zc.512` | 512 | 512 | 62 | 64 | 62 [2] | Published |
| `1tc.1024` | 1,024 | 1,024 | 196 | 196 | 196 [2] | Published |
| `1tc.2048` (`sorrell8`) | 2,048 | 2,048 | 348 | 370 | 352 [2] | Published |
| `2dc.1024` (`sorrell3`) | 1,024 | 256 | 16 | 18 | 16 [1] | Published |
| `cod105` | 1,024 | 1,024 | 12 | 12 | 12 [1] | Published |

MIPLIB writes the values as negative numbers, because it only minimizes. `sorrell8` has two words less than `1tc.2048`, the ones without any edge. So its value is 350 instead of 352. We recognized `2dc.1024` and `cod105` by the sizes and the values of the instances.

## Source

- **Problem and data:** the page of Sloane [2] describes the graphs, except for `cod105`. The code computes them, so there is no `instances.csv`. We compared twelve of them with the files of Sloane, and they have the same edges.

References:

1. MIPLIB 2017, instances [`sorrell3`](https://miplib.zib.de/instance_details_sorrell3.html), [`sorrell8`](https://miplib.zib.de/instance_details_sorrell8.html) and [`cod105`](https://miplib.zib.de/instance_details_cod105.html).
2. N. J. A. Sloane, ["Challenge Problems: Independent Sets in Graphs"](https://oeis.org/A265032/a265032.html), 2000-2015.
