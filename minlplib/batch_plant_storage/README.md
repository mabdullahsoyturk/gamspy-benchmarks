# Batch plant design with storage tanks

A plant makes ten products in batches. Each batch goes through ten stages. A stage can have several equal units: some of them share a batch, and groups of them can take turns. Between two stages there can be a storage tank, and then the batches before and after it can have different sizes. Choose the units, their volumes and the tanks, so that everything is made in time at the lowest cost.

This is the instance `batchs101006m` of MINLPLib [1]. Ravemark [2] studies this kind of plant. A similar problem with one kind of parallel units and no tanks is [Multiproduct batch plant design](../batch_plant_design/README.md).

## Formulation

**Sets**

- $`I`$: products
- $`J = \{1, \dots, 10\}`$: stages
- $`N = \{1, \dots, 6\}`$: possible numbers of units

**Parameters**

- $`q_i`$: amount to make (`demand` in the code)
- $`s_{ij}`$: volume that a unit of product needs (`size_factor`)
- $`t_{ij}`$: hours that a batch takes (`time`)
- $`H`$: hours for the whole production (`horizon`)
- $`c, \gamma`$ and $`c', \gamma'`$: factor and exponent of the cost of a unit and of a tank (`unit_cost` and `tank_cost`)
- $`\sigma`$: volume of a tank for a unit of product in a batch (`tank_factor`)
- $`\phi`$: how much larger a batch can be on one side of a tank (`most_change`)
- $`L`$: least volume of a tank (`tank`)
- $`\varepsilon`$: tiny volume that stands for no tank, because 0 has no logarithm (`no_tank`)

**Variables**

All of them except for the binary ones are logarithms, which makes the model convex.

- $`v_j`$: volume of a unit, from 300 to 3,500 (`volume`)
- $`b_{ij}`$: size of a batch (`batch`)
- $`\tau_i`$: hours for a unit of product (`cycle`)
- $`m_j`$: number of units that share a batch (`together`)
- $`n_j`$: number of groups that take turns (`in_turns`)
- $`k_j`$: volume of the tank behind a stage, up to 15,000 (`tank`)
- $`y_{jn}, z_{jn} \in \{0, 1\}`$: 1 for this number of units and of groups (`choose_together` and `choose_in_turns`)
- $`x_j \in \{0, 1\}`$: 1 if there is a tank behind the stage (`build_tank`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} c \exp (m_j + n_j + \gamma v_j) + \sum_{j < 10} c' \exp (\gamma' k_j) \\
\text{s.t.} \quad & m_j = \sum_{n \in N} y_{jn} \ln n, \quad \sum_{n \in N} y_{jn} = 1 && \forall j \\
& n_j = \sum_{n \in N} z_{jn} \ln n, \quad \sum_{n \in N} z_{jn} = 1 && \forall j \\
& v_j + m_j \ge \ln s_{ij} + b_{ij} && \forall i, j \\
& \tau_i + n_j + b_{ij} \ge \ln t_{ij} && \forall i, j \\
& \sum_{i \in I} q_i \exp (\tau_i) \le H \\
& | b_{ij} - b_{i,j+1} | \le x_j \ln \phi && \forall i,\ j < 10 \\
& k_j \ge \ln \varepsilon + x_j \ln (L / \varepsilon) && \forall j < 10 \\
& k_j \ge \ln \sigma + \max \{ b_{ij}, b_{i,j+1} \} \text{ if } x_j = 1 && \forall i,\ j < 10
\end{aligned}
```

The constraints say, in order:

1. The numbers of units and of groups are whole numbers from 1 to 6.
2. A batch fits in the units that share it.
3. The slowest stage decides how fast a product is made.
4. Everything is made in time.
5. Without a tank, a batch has the same size before and after. With a tank, it can be up to $`\phi`$ times as large.
6. A tank has at least the volume $`L`$, and it can hold the batches from both sides. The code writes the last condition with a large constant.

**How it is solved**

A solver for convex problems with binary variables, such as SBB, takes very long here. The code uses outer approximation [3] instead. A convex curve is above all of its tangents, so a linear model with some tangents instead of the exponential functions gives a lower bound for the cost. In each round, CPLEX solves this linear model and chooses the units and tanks. Then CONOPT, called by SBB, finds the best sizes for these choices, which gives a real plant. If its cost isn't equal to the bound yet, its sizes give new tangents for the next round. The code stops with an error if there are no sizes for the chosen units, which doesn't happen with this data.

The code has separate variables for the hours and the costs without logarithms (`hours`, `unit_cost` and `tank_cost`), so that only three constraints have exponential functions. It also has limits for the batches and cycles that follow from the constraints.

## Run it

```bash
uv run python minlplib/batch_plant_storage/gamspy_model.py
```

It fits the demo license.

There is no `instances.csv`. The data is in [data/products.csv](data/products.csv), [data/stages.csv](data/stages.csv) and [data_loader.py](data_loader.py).

## Results

The lower bound of the last round is equal to the cost, so the solution is optimal. The sizes are those of the linear model with all tangents and of the exact model.

| Instance | Model | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `batchs101006m` | linear | 307 | 987 | 672,756.53 | | |
| `batchs101006m` | exact | 307 | 639 | 672,756.53 | 672,756.53 | Proven |
| `batchs101006m` | with the two limits below | 307 | 648 | 769,440.42 | 769,440.42 [1] | Published |

The cost includes 1.50 for each missing tank, because its tiny volume isn't exactly 0.

**Why the value on MINLPLib is higher**

MINLPLib lists 769,440.42. Its file has the same numbers, but its variables have two limits that exclude better plants:

- A batch may never be larger than what a single unit of the largest size can hold at every stage. But behind a tank, a batch can have another size, so only the units of its own stage matter. In our plant, many batches are larger than this limit.
- The volume of each tank is at least 100, also if there is no tank. This contradicts the constraint for a missing tank, so there has to be one behind each stage.

With these two limits, our model gives the published value, and a test checks this. Without them, the plant is 13% cheaper and only needs four tanks.

Pyomo's example has the second limit, too, but it leaves out the constraint for a missing tank. So each missing tank costs as much as one with a volume of 100. Its comments say that the original formulation has a volume of 0 there, and our model follows this formulation.

## Source

- **Problem:** the description in Pyomo's example. Ravemark [2] studies this kind of plant. The original files of the CMU-IBM collection are only in the Internet Archive.
- **Data:** the example [`batchProcessing`](https://github.com/Pyomo/pyomo/blob/main/examples/gdp/batchProcessing.py) of Pyomo, which has a [3-clause BSD license](DATA_LICENSE). Only the numbers are used here. We compared them with the file of MINLPLib, and they agree.

References:

1. MINLPLib, instance [`batchs101006m`](https://www.minlplib.org/batchs101006m.html).
2. D. Ravemark, "Optimization models for design and operation of chemical batch processes", PhD thesis, ETH Zürich (1995).
3. M. A. Duran and I. E. Grossmann, "An outer-approximation algorithm for a class of mixed-integer nonlinear programs", *Mathematical Programming* 36, 3 (1986), pages 307-339.
