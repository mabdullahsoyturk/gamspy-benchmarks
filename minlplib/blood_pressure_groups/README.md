# Maximum likelihood of blood pressure groups

The blood pressure of 235 people was measured. Perhaps they belong to three groups, for example with low, normal and high pressure, and the pressures of each group follow a normal distribution. Find the size, the mean and the standard deviation of each group, so that the measured pressures are as likely as possible.

This is the problem of the instance `like` of MINLPLib [1]. It is from a book by Bracken and McCormick [2].

## Formulation

**Sets**

- $`i \in I`$: measured blood pressures
- $`g \in G`$: groups

**Parameters**

- $`p_i`$: blood pressure (`pressure` in the code)
- $`n_i`$: number of people with this pressure (`people`)
- $`\underline{\sigma}`$: smallest standard deviation of a group (`smallest_deviation`)

**Variables**

- $`a_g \ge 0.1`$: part of the people that is in the group (`share`)
- $`\mu_g`$: mean of the group (`mean`)
- $`\sigma_g \ge \underline{\sigma}`$: standard deviation of the group (`deviation`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{i \in I} n_i \ln \left( \sum_{g \in G} \frac{a_g}{\sqrt{2 \pi} \, \sigma_g} \exp \left( -\frac{(p_i - \mu_g)^2}{2 \sigma_g^2} \right) \right) \\
\text{s.t.} \quad & \sum_{g \in G} a_g = 1 \\
& \mu_g \le \mu_{g+1} && \forall g \in G \setminus \{\text{last}\}
\end{aligned}
```

The objective is the logarithm of the likelihood. The first constraint puts each person in a group. The second one sorts the groups, because otherwise each solution would exist six times.

The problem is nonconvex and has many local optima. The code therefore starts the solver from 20 random points and keeps the best solution.

**The smallest standard deviation**

This limit is important. If a group has its mean exactly at a measured pressure and gets narrower and narrower, the likelihood grows without limit. Such a group says nothing about the people.

The source has a limit of 0.1, which is too small to prevent this: the best solution that we know with it puts two groups on the single pressures 140 and 160, with a value of -1,057.978. We use 2.5 instead. The pressures were measured in steps of 5, so a group can't be narrower than half a step. The limit isn't reached in our best solution.

The instance on MINLPLib doesn't have a limit at all, only that $`\sigma_g`$ isn't negative. Its best solution has a logarithm of the likelihood of +160.62, which is -160.62 on the page because MINLPLib minimizes. Such a value is only possible with very narrow groups, so it isn't a useful reference. The page also has this value as a bound. That can't be right for a problem without a limit, unless the solver adds limits of its own.

## Run it

```bash
uv run python minlplib/blood_pressure_groups/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found local optima. This is the best one:

| Instance | Variables | Constraints | Logarithm of the likelihood | Reference value | Type |
|---|---|---|---|---|---|
| `like` | 9 | 3 | **-1,138.3549** | -1,138.4106 [1] | Published |

The reference is the solution `p1` on MINLPLib, which has no narrow groups. Its value there has a positive sign. Our model also finds this solution, but another one is a little better. We don't know if it is the global optimum. 105 starts found nothing better.

| Group | Share | Mean | Standard deviation |
|---|---|---|---|
| 1 | 25.5% | 128.8 | 10.3 |
| 2 | 59.4% | 158.3 | 21.7 |
| 3 | 15.1% | 222.2 | 18.5 |

## Source

- **Problem:** Bracken and McCormick [2]. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`like`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_like.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`like`](https://www.minlplib.org/like.html).
2. J. Bracken and G. P. McCormick, *Selected Applications of Nonlinear Programming*, John Wiley and Sons (1968), chapter 8.5, pages 90-92.
