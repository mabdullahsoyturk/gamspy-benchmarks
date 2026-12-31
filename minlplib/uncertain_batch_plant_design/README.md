# Batch plant design with uncertain demand

A plant makes two products in batches. Each batch goes through three stages with one piece of equipment each. The equipment must be bought before the demand is known. Large equipment costs more, but makes larger batches, so more can be sold when the demand is high. Choose the sizes so that the cost minus the expected revenue is as low as possible.

These are the instances `ex8_2_1b` and `ex8_2_4b` of MINLPLib [1]. They have the same data, but differ in how the products share the equipment:

- **`ex8_2_1b`:** the plant first makes all batches of one product, and then all of the other one.
- **`ex8_2_4b`:** batches of both products can take turns, and wait between the stages for as long as needed.

## Formulation

**Sets**

- $`i \in I`$: products
- $`j \in J`$: stages
- $`s \in S`$: demand scenarios

**Parameters**

- $`r_{ij}`$: volume that a unit of the product needs in the stage (`size` in the code)
- $`t_{ij}`$: time of a batch in the stage (`time`)
- $`p_i`$: price of a unit of the product (`price`)
- $`D_{is}`$: demand in the scenario (`demand`)
- $`w_s`$: weight of the scenario (`weight`)
- $`L_i`$: least production, which is the smallest possible demand (`least_production`)
- $`a = 3`$, $`\beta = 0.6`$: numbers for the cost of the equipment (`data.cost_factor` and `data.cost_exponent`)
- $`H = 8`$: time that the plant has (`data.horizon`)

**Variables**

- $`500 \le V_j \le 4500`$: volume of the equipment (`volume`)
- $`B_i`$: amount in a batch (`batch`)
- $`L_i \le Q_{is} \le D_{is}`$: production in the scenario (`production`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{j \in J} a V_j^{\beta} - \sum_{s \in S} w_s \sum_{i \in I} p_i Q_{is} \\
\text{s.t.} \quad & V_j \ge r_{ij} B_i && \forall i \in I, j \in J \\
& \sum_{i \in I} \frac{Q_{is}}{B_i} \max_{j \in J} t_{ij} \le H && \forall s \in S \quad \text{(one product after the other)} \\
& \sum_{i \in I} \frac{Q_{is}}{B_i} t_{ij} \le H && \forall j \in J, s \in S \quad \text{(mixed)}
\end{aligned}
```

The constraints say, in order:

1. A batch fits into the equipment.
2. If the products are made one after the other, a new batch can start as soon as the slowest stage is free again. The fraction is the number of batches, which doesn't have to be an integer.
3. If the batches are mixed, each stage only needs enough time for its own work.

Each instance has only one of the last two constraints. The source also gives a lower limit for the batches, which has no effect here: $`500 / \max_j r_{ij}`$.

### Scenarios

The demands have normal distributions with means of 200 and 100 and a standard deviation of 10, cut off at four standard deviations. The expected revenue is an integral over both demands. The source replaces it by a weighted sum over 5 × 5 points (Gaussian quadrature), and each point is a scenario.

Five points for each product are few for such a distribution. The weights add up to 1.12 and not to 1, so the revenue is counted too high. We keep this, because the reference values need it.

## Run it

```bash
uv run python minlplib/uncertain_batch_plant_design/gamspy_model.py           # ex8_2_4b
uv run python minlplib/uncertain_batch_plant_design/gamspy_model.py ex8_2_1b
```

Both fit the demo license. The numbers are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found local optima. MINLPLib lists lower bounds that are equal to these values, so they are global optima.

| Instance | Variables | Constraints | Cost minus expected revenue | Reference value | Type |
|---|---|---|---|---|---|
| `ex8_2_1b` | 55 | 31 | -979.178 | -979.178 [1] | Published |
| `ex8_2_4b` | 55 | 81 | -1,197.132 | -1,197.132 [1] | Published |

| Instance | Stage 1 | Stage 2 | Stage 3 | Batch of product 1 | Batch of product 2 |
|---|---|---|---|---|---|
| `ex8_2_1b` | 1,800 | 2,700 | 3,600 | 900 | 450 |
| `ex8_2_4b` | 1,200 | 1,800 | 2,400 | 600 | 300 |

Both plants need exactly the 8 hours to make the average demand. With mixed batches, equipment of two thirds of the size is enough, because the first product is slow in stage 2 and the second one in stage 1.

## Source

- **Problem:** Harding and Floudas [2] and chapter 8 of the handbook [3]. We had no access to them, so the problem definition is the description and the equations in the files below.
- **Data:** the test problems [`ex8.2.1`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.2.1.gms) and [`ex8.2.4`](https://web.archive.org/web/2012id_/http://titan.princeton.edu/TestProblems/chapter8/ex8.2.4.gms) of the handbook, in the Internet Archive. They state no license. Only the numbers are used here, and the model is written from the problem definition. The source gives no units, so the liters, kilograms and hours in the code are our choice. One quadrature weight in the source has a typing error (0.23692885 instead of 0.23692689), which has no visible effect. We compute the weights.

References:

1. MINLPLib, instances [`ex8_2_1b`](https://www.minlplib.org/ex8_2_1b.html) and [`ex8_2_4b`](https://www.minlplib.org/ex8_2_4b.html).
2. S. T. Harding and C. A. Floudas, "Global Optimization in Multiproduct and Multipurpose Batch Design Under Uncertainty", *Industrial and Engineering Chemistry Research* 36, 5 (1997), pages 1644-1664.
3. C. A. Floudas and others, *Handbook of Test Problems in Local and Global Optimization*, Kluwer (1999).
