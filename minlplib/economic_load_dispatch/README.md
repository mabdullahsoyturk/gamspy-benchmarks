# Economic load dispatch

Three generators are running. Decide how much power each one produces, so that together they cover the demand and the losses of the network at the lowest cost.

This is the instance `dispatch` of MINLPLib [1]. The problem is an example in a textbook by Wood and Wollenberg [2]. In contrast to [unit commitment](../../or_library/unit_commitment/README.md), all generators are already running, and there is only one period.

## Formulation

**Sets**

- $`g, h \in G`$: generators

**Parameters**

- $`D`$: demand in MW (`demand` in the code)
- $`l_g`$, $`u_g`$: least and most power of generator $`g`$ (`lower` and `upper`)
- $`a_g`$, $`b_g`$, $`c_g`$: fixed, linear and quadratic cost of generator $`g`$ (`fixed_cost`, `linear_cost` and `quadratic_cost`)
- $`B_0`$: loss of the network without any power (`fixed_loss`)
- $`B_g`$, $`B_{gh}`$: linear and quadratic loss (`linear_loss` and `quadratic_loss`)

**Variables**

- $`p_g`$: power of generator $`g`$ in MW (`power`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{g \in G} \left( a_g + b_g p_g + c_g p_g^2 \right) \\
\text{s.t.} \quad & \sum_{g \in G} p_g \ge D + B_0 + \sum_{g \in G} B_g p_g + \sum_{g \in G} \sum_{h \in G} B_{gh} p_g p_h \\
& l_g \le p_g \le u_g && \forall g \in G
\end{aligned}
```

The losses grow with the square of the power. The formula with the coefficients $`B`$ is a common approximation, so the network itself is not in the model.

The model is convex, so every local optimum is a global one.

## Run it

```bash
uv run python minlplib/economic_load_dispatch/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py). The source gives the linear and quadratic loss coefficients multiplied by 100, but not $`B_0`$. We follow that scaling to match the instance, but it may differ from the textbook, which we had no access to.

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `dispatch` | 3 | 1 | 3,155.29 | 3,155.29 [1] | Published |

The generators produce 50.0, 75.5 and 93.3 MW. The first one has the highest linear cost and runs at its lower limit. Of the power, 8.7 MW is lost.

## Source

- **Problem:** Wood and Wollenberg [2].
- **Data:** the model [`dispatch`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_dispatch.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`dispatch`](https://www.minlplib.org/dispatch.html).
2. A. J. Wood and B. F. Wollenberg, *Power Generation, Operation and Control*, John Wiley and Sons (1984), example problem 4E, pages 85-88.
