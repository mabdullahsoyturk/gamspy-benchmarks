# Machine selection in just-in-time flow shops

A factory makes several products, and each one passes through the same stages. Every stage has a number of equal machines, which share the work on the products. Decide how many machines to buy for each stage. More machines are faster but cost money, and stages with different speeds cause costs, too, because parts pile up or machines wait.

This is the instance `jit1` of MINLPLib [1]. The problem is from Gunasekaran et al. [2] and was also studied by Gutierrez and Sahinidis [3].

## Formulation

**Sets**

- $`p \in P`$: products
- $`s \in S`$: stages in the order of production

**Parameters**

- $`D_p`$: demand, and $`Q_p`$: size of a batch (`demand` and `batch` in the data)
- $`\pi_{ps}`$: part of the machines at stage $`s`$ that work on product $`p`$ (`share` in the data)
- $`\tau_{ps}`$: time for one unit on one machine (`unit_time` in the data). More expensive machines are faster.
- $`r_{ps} = \pi_{ps} / (\tau_{ps} Q_p)`$: batches in a unit of time for each machine (`rate`)
- $`\alpha_{ps}`$: cost of the time that a batch spends at a stage (`delay_cost` in the data)
- $`a_s = \sum_{p \in P} \alpha_{ps} D_p / (Q_p r_{ps})`$: cost of the time of all batches if stage $`s`$ had only one machine (`delay_cost` in the model)
- $`\beta_{ps}`$: cost of different rates at stage $`s`$ and the next one (`imbalance_cost`)
- $`\mu_s`$: price of a machine (`machine_cost`), and $`B`$: budget
- $`\omega_s`$: resource that a machine needs, for example space (`machine_resource`), and $`R`$: amount of this resource

**Variables**

- $`n_s \in \{1, 2, \dots\}`$: number of machines (`machines`)
- $`u_s \ge 0`$: time that the stage needs, compared with a stage that has one machine (`slowness`)
- $`d_{ps} \ge 0`$: difference between the rates at stage $`s`$ and the next one (`imbalance`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{s \in S} a_s u_s + \sum_{p \in P} \sum_{s \in S \setminus \{\text{last}\}} \beta_{ps} d_{ps} + \sum_{s \in S} \mu_s n_s \\
\text{s.t.} \quad & u_s n_s \ge 1 && \forall s \in S \\
& -d_{ps} \le r_{ps} n_s - r_{p,s+1} n_{s+1} \le d_{ps} && \forall p \in P, \forall s \in S \setminus \{\text{last}\} \\
& \sum_{s \in S} \mu_s n_s \le B \\
& \sum_{s \in S} \omega_s n_s \le R
\end{aligned}
```

The objective adds up the cost of time, the cost of different rates and the price of the machines. The first constraint says that $`n`$ machines need $`1/n`$ of the time. The second one makes $`d_{ps}`$ the absolute difference of the rates. The last two are the limits for money and the other resource.

The first constraint describes a second-order cone, so the model is convex except for the integer variables, and CPLEX can prove the optimum. In the source, the time is a fraction with the number of machines in the denominator instead.

## Run it

```bash
uv run python minlplib/just_in_time_flow_shop/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CPLEX proved that the solution is optimal.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `jit1` | 20 | 24 | 173,983.30 | 173,983.33 [1] | Published |

The difference comes from the tolerance of the solver for the first constraint. The best solution has three machines at every stage. The time costs about 80,500, the machines 61,500 and the different rates 32,000.

The source has nine cases with other batch sizes and machine prices. MINLPLib only has the first one, so we left out the others.

## Source

- **Problem:** Gunasekaran et al. [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`jit`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_jit.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`jit1`](https://www.minlplib.org/jit1.html).
2. A. Gunasekaran, S. K. Goyal, T. Martikainen and P. Yli-Olli, "Equipment Selection Problems in Just-in-Time Manufacturing Systems", *Journal of the Operational Research Society* 44 (1993), pages 345-353.
3. R. A. Gutierrez and N. V. Sahinidis, "A Branch-and-Bound Approach for Machine Selection in Just-in-Time Manufacturing Systems", *International Journal of Production Research* 34 (1996), pages 797-818.
