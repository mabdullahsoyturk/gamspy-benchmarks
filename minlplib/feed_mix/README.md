# Chance-constrained feed mix

Mix cattle feed from barley, oats, sesame and groundnut meal at the lowest cost. The mix must have enough protein and fat, but the protein content of each feed varies. A mix that has enough on average would have too little half of the time, so the requirement must be met with a probability of 95%.

This is the instance `chance` of MINLPLib [1]. The problem is from a book by Bracken and McCormick [2].

## Formulation

**Sets**

- $`f \in F`$: feeds
- $`n \in N`$: nutrients

**Parameters**

- $`p_f`$: price of a ton of feed $`f`$ in guilders (`price` in the code)
- $`r_n`$: least percentage of nutrient $`n`$ in the mix (`requirement`)
- $`\mu_{nf}`$: average percentage of nutrient $`n`$ in feed $`f`$ (`mean`)
- $`\sigma^2_{nf}`$: variance of that percentage (`variance`)
- $`z = 1.645`$: 95% quantile of the standard normal distribution

**Variables**

- $`x_f \ge 0`$: share of feed $`f`$ in the mix (`share`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{f \in F} p_f x_f \\
\text{s.t.} \quad & \sum_{f \in F} x_f = 1 \\
& \sum_{f \in F} \mu_{nf} x_f - z \sqrt{\sum_{f \in F} \sigma^2_{nf} x_f^2} \ge r_n && \forall n \in N
\end{aligned}
```

The second constraint replaces the probability. The contents of the feeds are independent and normally distributed, so the content of the mix is too, with the average and the standard deviation (the square root) in the formula. A normally distributed value is above its average minus $`z`$ standard deviations with a probability of 95%.

The fat content doesn't vary, so its variance is 0, and that constraint is linear. The model is convex, so every local optimum is a global one.

## Run it

```bash
uv run python minlplib/feed_mix/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Cost of a ton | Reference value | Type |
|---|---|---|---|---|---|
| `chance` | 4 | 3 | 29.8944 | 29.8944 [1] | Published |

The mix has 23.4% protein on average, although only 21% is required. If the average were enough, the mix would cost 28.94.

## Source

- **Problem:** Bracken and McCormick [2].
- **Data:** the model [`chance`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chance.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`chance`](https://www.minlplib.org/chance.html).
2. J. Bracken and G. P. McCormick, *Selected Applications of Nonlinear Programming*, John Wiley and Sons, New York (1968), chapter 9, pages 94-100.
