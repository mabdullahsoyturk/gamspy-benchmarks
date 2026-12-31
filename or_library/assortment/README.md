# Assortment

Cut rectangular pieces from larger stock rectangles. There are several types of stock rectangles, but only two or three types can be used. Choose these types, and decide how to cut them, so that the total cost is as low as possible.

At least a given number of each piece must be cut, and there is also a highest number. Every cut must be a guillotine cut: it goes in a straight line through the whole plate, parallel to a side, and gives two smaller plates. Pieces can't be rotated.

A stock rectangle has a fixed cost, wasted area has a cost, and pieces can have a value. In the OR-Library instances, the fixed costs and the values are 0 and each unit of wasted area costs 1. So the total cost is the wasted area.

## Formulation

As in [unconstrained guillotine cutting](../unconstrained_guillotine_cutting/README.md), each cut turns one plate into two smaller ones, and each plate can also become a piece. The model counts how often this happens for each plate size.

**Sets**

- $`i \in I`$: pieces
- $`s \in S`$: types of stock rectangles
- $`p \in P`$: plate sizes
- $`k \in K`$: possible cuts. A cut is a plate size, a direction and a position.
- $`K_p \subseteq K`$: cuts that divide plate $`p`$ (`divides` in the code)
- $`S_p \subseteq S`$: stock rectangles that are plate $`p`$ before the first cut (`starts_as` in the code)
- $`F`$: pairs $`(p, i)`$ where piece $`i`$ fits on plate $`p`$ (`fits` in the code)

**Parameters**

- $`c_s`$: fixed cost of stock rectangle $`s`$, plus the cost of wasting its whole area (`stock_cost` in the code)
- $`v_i`$: value of piece $`i`$, plus the cost of wasting its area (`piece_value` in the code)
- $`l_i`$, $`h_i`$: lowest and highest number of pieces $`i`$ (`lowest` and `highest` in the code)
- $`a_{kp}`$: number of plates $`p`$ that cut $`k`$ gives, which is 0, 1 or 2 (`parts` in the code)
- $`T`$: how many types of stock rectangles can be used (`max_types` in the code)
- $`M`$: the sum of all $`h_i`$. No solution needs more stock rectangles than this (`most` in the code).

**Variables**

- $`z_s \in \{0, 1\}`$: 1 if stock rectangles of type $`s`$ are used (`use_type` in the code)
- $`u_s \in \{0, 1, 2, \dots\}`$: number of stock rectangles of type $`s`$ (`use` in the code)
- $`x_k \in \{0, 1, 2, \dots\}`$: how often cut $`k`$ is made (`cut` in the code)
- $`y_{pi} \in \{0, 1, 2, \dots\}`$: number of plates $`p`$ that become a piece $`i`$ (`take` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{s \in S} c_s u_s - \sum_{(p,i) \in F} v_i y_{pi} \\
\text{s.t.} \quad & \sum_{i : (p,i) \in F} y_{pi} + \sum_{k \in K_p} x_k \le \sum_{s \in S_p} u_s + \sum_{k \in K} a_{kp} x_k && \forall p \in P \\
& l_i \le \sum_{p : (p,i) \in F} y_{pi} \le h_i && \forall i \in I \\
& \sum_{s \in S} z_s \le T \\
& u_s \le M z_s && \forall s \in S \\
& z_s \in \{0, 1\},\ u_s \in \{0, 1, 2, \dots\} && \forall s \in S \\
& x_k \in \{0, 1, 2, \dots\} && \forall k \in K \\
& y_{pi} \in \{0, 1, 2, \dots\} && \forall (p,i) \in F
\end{aligned}
```

In the first constraint, the left side counts the plates of a size that are used, as a piece or for another cut. The right side counts the plates of that size that exist. The second constraint is split into `at_least` and `at_most` in the code.

The plates and cuts come from [guillotine_cutting.py](../../common/guillotine_cutting.py), which leaves out cuts that are never needed.

## Run it

```bash
uv run python or_library/assortment/gamspy_model.py            # assort10
uv run python or_library/assortment/gamspy_model.py assort1    # needs a full license
```

The first one fits the demo license.

[instances.csv](instances.csv) lists all 12 instances. The files don't say how many types of stock rectangles can be used. That number is in table 1 of Beasley's paper [1], and [data_loader.py](data_loader.py) adds it.

## Results

CPLEX, GAMSPy's default solver for this model, solved every instance below to proven optimality. OR-Library says that the optimal values aren't known. The last column shows the waste that Beasley's heuristic reached [1].

| Instance | Stock types | Types allowed | Pieces | Variables | Constraints | Wasted area | Reference value | Type | Waste | Waste in [1] |
|---|---|---|---|---|---|---|---|---|---|---|
| `assort1` | 10 | 2 | 10 | 2,572 | 324 | 20,738 | 20,738 | Proven | 6.39% | 7.69% |
| `assort4` | 10 | 3 | 10 | 2,853 | 379 | 16,240 | 16,240 | Proven | 5.49% | 6.63% |
| `assort8` | 10 | 2 | 20 | 15,170 | 1,113 | 189,833 | 189,833 | Proven | 4.67% | 5.48% |
| `assort10` | 10 | 3 | 10 | 1,507 | 222 | 220,101 | 220,101 | Proven | 11.03% | 13.80% |
| `assort12` | 10 | 3 | 30 | 17,905 | 1,199 | 278,998 | 278,998 | Proven | 4.79% | 5.89% |

For `assort2`, `assort3`, `assort5`, `assort6`, `assort7` and `assort11`, CPLEX finds good solutions quickly, but it takes long to prove that they are optimal. `assort9` is the hardest one.

## Source

- **Instances:** [OR-Library, assortment](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/assortinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** Beasley [1].
- **Formulation:** adapted from F. Furini, E. Malaguti and D. Thomopulos. See [unconstrained guillotine cutting](../unconstrained_guillotine_cutting/README.md#source). Beasley's own model needs a list of all cutting patterns.

References:

1. J. E. Beasley, ["An Algorithm for the Two-Dimensional Assortment Problem"](https://doi.org/10.1016/0377-2217(85)90179-1), *European Journal of Operational Research* 19 (1985), 253–261. A [scan](https://people.brunel.ac.uk/~mastjjb/jeb/papers/ejor_85.pdf) is available on the author's site.
