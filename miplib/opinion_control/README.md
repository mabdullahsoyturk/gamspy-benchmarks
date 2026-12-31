# Optimal control of opinions

Eleven voters discuss a question, and their opinions are numbers between 0 and 1. In each round, a voter listens to all opinions that are at most 0.15 away from the own one, and takes their mean as the new opinion. A campaign also states one opinion in each round, and the voters treat it like any other opinion. Choose these statements so that as many voters as possible have an opinion between 0.375 and 0.625 in the end.

R. Hegselmann, S. König, S. Kurz, C. Niemann and J. Rambau studied this problem [1], and Rambau submitted two models to MIPLIB [2, 3]. The rule for the voters is known as the Hegselmann-Krause model of bounded confidence.

## Formulation

**Sets**

- $`I = \{1, \dots, 11\}`$: voters, ordered by their opinion. They never change this order.
- $`T = \{0, \dots, N\}`$: times. Round $`t + 1`$ is between the times $`t`$ and $`t + 1`$, for $`t < N`$ (`now`).
- $`C`$: triples $`(i, u, w)`$ with $`u \le i \le w`$ (`c`). Voter $`i`$ can listen to exactly the voters from $`u`$ to $`w`$.

**Parameters**

- $`s_i = (i - 1) / 10`$: first opinion (`start`)
- $`\varepsilon = 0.15`$: how far away an opinion can be so that a voter listens to it (`radius`)
- $`\bar\varepsilon = \varepsilon + 10^{-5}`$: from here on, it is too far away (`outside`)
- $`[l, r] = [0.375, 0.625]`$: opinions of convinced voters (`target`)

**Variables**

- $`x_t \in [0, 1]`$: opinion of the campaign (`control`)
- $`y_{it} \in [0, 1]`$: opinion of the voter, with $`y_{i0} = s_i`$ (`opinion`)
- $`g_{iuwt} \in \{0, 1\}`$ for $`(i, u, w) \in C`$: 1 if voter $`i`$ listens to the voters from $`u`$ to $`w`$ (`listen`)
- $`n_{ijt} \in \{0, 1\}`$ for $`i < j`$: 1 if voters $`i`$ and $`j`$ listen to each other (`near`)
- $`f_{it}, a_{it}, b_{it} \in \{0, 1\}`$: 1 if the voter listens to the campaign, or if the campaign is too far above or below (`follow`, `above` and `below`)
- $`p_{it} \in [-2\varepsilon, 2\varepsilon]`$: $`y_{i,t+1} - x_t`$ if the voter listens to the campaign, and 0 otherwise (`push`)
- $`z_i \in \{0, 1\}`$: 1 if the voter is convinced in the end (`convinced`)

**Model**

All constraints with $`t`$ are for $`t < N`$, except for the order.

```math
\begin{aligned}
\max \quad & \sum_{i} z_i \\
\text{s.t.} \quad & \sum_{u,w} g_{iuwt} = 1 && \forall i, t \\
& n_{ijt} = \sum_{u} \sum_{w \ge j} g_{iuwt} = \sum_{u \le i} \sum_{w} g_{juwt} && \forall i < j,\ t \\
& \bar\varepsilon (1 - n_{ijt}) \le y_{jt} - y_{it} \le \varepsilon + (1 - \varepsilon)(1 - n_{ijt}) && \forall i < j,\ t \\
& f_{it} + a_{it} + b_{it} = 1 && \forall i, t \\
& \bar\varepsilon - (1 + \bar\varepsilon)(1 - a_{it}) \le x_t - y_{it} \le \varepsilon + (1 - \varepsilon) a_{it} && \forall i, t \\
& \bar\varepsilon - (1 + \bar\varepsilon)(1 - b_{it}) \le y_{it} - x_t \le \varepsilon + (1 - \varepsilon) b_{it} && \forall i, t \\
& |p_{it}| \le 2 \varepsilon f_{it} && \forall i, t \\
& |y_{i,t+1} - x_t - p_{it}| \le 1 - f_{it} && \forall i, t \\
& \Big|(w - u + 1) y_{i,t+1} + p_{it} - \sum_{j=u}^{w} y_{jt}\Big| \le (w - u + 1 + 2 \varepsilon)(1 - g_{iuwt}) && \forall (i, u, w) \in C,\ t \\
& y_{i-1,t} \le y_{it} && \forall i > 1,\ t \\
& l z_i \le y_{iN} \le r + (1 - r)(1 - z_i) && \forall i
\end{aligned}
```

Each absolute value is two linear constraints in the code. The constraints say, in order:

1. A voter listens to one group of neighbors in the order.
2. If voter $`i`$ listens to voter $`j`$, then $`j`$ also listens to $`i`$.
3. They do this exactly if their opinions are near.
4. A voter listens to the campaign, or it is too far above or too far below.
5. The next two constraints say when this is the case.
6. The campaign has no push on voters that don't listen to it.
7. Otherwise, the push is the difference to the next opinion.
8. The next opinion is the mean of all opinions that the voter listens to. With the campaign, $`(w - u + 2) y_{i,t+1} = \sum_j y_{jt} + x_t`$, and without it, $`(w - u + 1) y_{i,t+1} = \sum_j y_{jt}`$.
9. The voters keep their order. This follows from the other constraints, but it helps the solver.
10. A convinced voter has a desired opinion in the end.

An opinion can't be between $`\varepsilon`$ and $`\bar\varepsilon`$ away. Without this margin, errors of rounding could decide who listens to whom. So the solutions are correct. But strictly, the upper bounds only hold for campaigns that respect this margin.

The code also has a function that simulates the discussion for given statements. The tests use it to check the solutions.

## Run it

```bash
uv run python miplib/opinion_control/gamspy_model.py       # 1 round
uv run python miplib/opinion_control/gamspy_model.py 4     # 4 rounds
```

One and two rounds fit the demo license.

## Results

CPLEX proved the results for one to four rounds. With five rounds, it found the published value in 15 minutes, but the upper bound was still 11.

| Rounds | Variables | Constraints | Convinced voters | Upper bound | Reference value | Type |
|---|---|---|---|---|---|---|
| 1 | 419 | 944 | 3 | 3 | 3 [1] | Published |
| 2 | 816 | 1,856 | 4 | 4 | 4 [1] | Published |
| 3 (`rocI-3-11`) | 1,213 | 2,768 | 5 | 5 | 5 [1] | Published |
| 4 | 1,610 | 3,680 | 6 | 6 | 6 [1] | Published |
| 5 (`rocII-5-11`) | 2,007 | 4,592 | 6 | 11 | 6 [1] | Published |

- The value for four rounds is from Table 5 of the paper. Table 1 has a 5 there, which is a mistake. Our solution has six convinced voters, and a calculation with exact fractions confirms it.
- `rocI-3-11` has the value -50,403. This is 5 voters after the last round, 4 after the second one and 3 after the first one. They have the weights 10,000, 100 and 1.
- `rocII-5-11` has the value -6.6755. The 6 is the number of voters, and the rest is a bonus for other voters that are close to the target. MIPLIB only minimizes, so its values are negative.

## Source

- **Problem and data:** the paper [1]. There is no `instances.csv`, because the data are only the numbers above. They are in [data_loader.py](data_loader.py). We found no license for them.

References:

1. R. Hegselmann, S. König, S. Kurz, C. Niemann and J. Rambau, "Optimal opinion control: the campaign problem", *Journal of Artificial Societies and Social Simulation* 18(3) (2015), article 18, [arXiv:1410.8419](https://arxiv.org/abs/1410.8419).
2. MIPLIB 2017, instances [`rocI-3-11`](https://miplib.zib.de/instance_details_rocI-3-11.html) and [`rocII-5-11`](https://miplib.zib.de/instance_details_rocII-5-11.html).
3. J. Rambau, models `rocI_3_11.zpl` and `rocII_5_11.zpl`, 2010. They are in his [submission](https://miplib2010.zib.de/contrib/submission2010/joerg_rambau/) to MIPLIB.
