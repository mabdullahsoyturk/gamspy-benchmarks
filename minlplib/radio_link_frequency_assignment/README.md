# Radio link frequency assignment

Each radio link needs one of its possible frequencies. If the frequencies of two links are too close, they disturb each other. There is a limit for the distance of many pairs of links, and each violated limit has a cost. Find the frequencies with the least cost.

This problem is also in MINLPLib, as the instance `celar6-sub0` [1]. The data is from the French Centre d'Électronique de l'Armement (CELAR) [2].

## Formulation

The links come in pairs, one for each direction between two places. The distance of their two frequencies is fixed. So the model has one choice for each pair of links, which gives both frequencies.

**Sets**

- $`I`$: pairs of links
- $`F_i`$: possible choices for a pair of links (`possible` in the code)
- $`E`$: two pairs of links with a common limit (`near`)

**Parameters**

- $`c_{ijfg}`$: sum of the costs of all limits that are violated if $`i`$ gets choice $`f`$ and $`j`$ gets choice $`g`$ (`cost`)

**Variables**

- $`x_{if} \in \{0, 1\}`$: 1 if $`i`$ gets choice $`f`$ (`choose`)
- $`y_{ijfg} \ge 0`$: 1 if $`i`$ gets choice $`f`$ and $`j`$ gets choice $`g`$ (`both`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(i,j) \in E} \sum_{f \in F_i} \sum_{g \in F_j} c_{ijfg} y_{ijfg} \\
\text{s.t.} \quad & \sum_{f \in F_i} x_{if} = 1 && \forall i \\
& \sum_{g \in F_j} y_{ijfg} = x_{if} && \forall (i,j) \in E,\ f \in F_i \\
& \sum_{f \in F_i} y_{ijfg} = x_{jg} && \forall (i,j) \in E,\ g \in F_j
\end{aligned}
```

The constraints say, in order:

1. Each pair of links gets one choice.
2. The combination of two choices matches the first one
3. and the second one.

MINLPLib's model has the product $`x_{if} x_{jg}`$ in the objective instead of $`y_{ijfg}`$. Our model is linear and has more variables, but CPLEX can prove the optimum with it.

The most important limits cost 1,000 each. The code leaves out all combinations that cost 1,000 or more. The best solution of this smaller model costs less than 1,000, so no solution with such a combination can be better.

## Run it

```bash
uv run python minlplib/radio_link_frequency_assignment/gamspy_model.py              # example
uv run python minlplib/radio_link_frequency_assignment/gamspy_model.py CELAR6-SUB0
```

`example` fits the demo license, but `CELAR6-SUB0` needs a full license. [example](data/example) is a small instance that we made up. `CELAR6-SUB0` is in an archive that the code downloads when it is first used, see [instances.csv](instances.csv).

## Results

CPLEX proved that these solutions are optimal.

| Instance | Pairs of links | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `example` | 6 | 1,436 | 272 | 61 | 61 | Proven |
| `CELAR6-SUB0` | 16 | 80,396 | 4,640 | 159 | 159 [1] | Published |

For `example`, the tests get the same cost with a separate method that tries all choices.

## Source

- **Problem and data:** the archive [`FullRLFAP.tgz`](https://miat.inrae.fr/schiex/Export/FullRLFAP.tgz) on the [page](https://miat.inrae.fr/schiex/rlfap.shtml) of T. Schiex. It states no license, but it asks everybody who reports results to thank the CELAR, which made the data available. `CELAR6-SUB0` is a part of the instance `scen06`, taken out by the ONERA/CERT.

References:

1. MINLPLib, instance [`celar6-sub0`](https://www.minlplib.org/celar6-sub0.html).
2. B. Cabon, S. de Givry, L. Lobjois, T. Schiex and J. P. Warners, "Radio link frequency assignment", *Constraints* 4 (1999), 79–89.
