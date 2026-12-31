# Social accounting matrix balancing

A social accounting matrix shows how much money the accounts of an economy, such as households or the government, get from each other. Each account pays as much as it gets, so the sum of its row equals the sum of its column. Real data have errors and don't add up. Find the corrected amounts that add up and need the least surprising errors.

This is the problem of the instances `cesam2cent` and `cesam2log` of MINLPLib [1]. The method is from a paper by Robinson, Cattaneo and El-Said [2].

## Formulation

**Sets**

- $`i, j \in I`$: accounts
- $`V, S \subset I \times I`$: cells that aren't empty. In the columns of activities, factors, companies and households, the shares are known ($`S`$, `trusted` in the code). In the other columns, the amounts are known ($`V`$).
- $`g \in G`$: two values of the domestic product, at factor cost and at market prices
- $`a \in A, b \in B, c \in C`$: possible errors of totals, of the products and of cells (`total_errors`, `product_errors`, `cell_errors`)

**Parameters**

- $`\hat x_{ij}`$: amount that account $`i`$ gets from $`j`$ in the data (`old_flow`)
- $`\hat s_{ij}`$: part of the money of account $`j`$ that $`i`$ gets, $`\hat x_{ij} / \sum_{i \in I} \hat x_{ij}`$ (`old_share`)
- $`\hat y_i`$: average of the row sum and the column sum in the data (`old_total`)
- $`d_{gij}`$: 1 if the cell is added to the product, -1 if it is subtracted, otherwise 0 (`part`)
- $`\hat z_g = \sum_{i, j \in I} d_{gij} \hat x_{ij}`$: product in the data (`old_product`)
- $`e^A_a, e^B_b, e^C_c`$: size of the error, as a number of standard errors
- $`q^A_a, q^B_b, q^C_c`$: expected chance of the error
- $`\sigma^A, \sigma^B, \sigma^C`$: standard errors, relative to the value (`total_error`, `product_error` and `cell_error` in the data)

**Variables**

- $`x_{ij}`$: corrected amount (`flow`)
- $`y_i`$: corrected total of the account (`total`)
- $`p^A_{ia}, p^B_{gb}, p^C_{ijc} \in [0, 1]`$: chance of the error (`total_chance`, `product_chance`, `cell_chance`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} \sum_{a \in A} p^A_{ia} \ln \frac{p^A_{ia}}{q^A_a} + \sum_{g \in G} \sum_{b \in B} p^B_{gb} \ln \frac{p^B_{gb}}{q^B_b} + \sum_{(i, j) \in V \cup S} \sum_{c \in C} p^C_{ijc} \ln \frac{p^C_{ijc}}{q^C_c} \\
\text{s.t.} \quad & \sum_{j \in I} x_{ij} = y_i && \forall i \in I & (1) \\
& \sum_{i \in I} x_{ij} = y_j && \forall j \in I & (2) \\
& y_i = \hat y_i \left( 1 + \sigma^A \sum_{a \in A} e^A_a p^A_{ia} \right) && \forall i \in I & (3) \\
& \sum_{i, j \in I} d_{gij} x_{ij} = \hat z_g \left( 1 + \sigma^B \sum_{b \in B} e^B_b p^B_{gb} \right) && \forall g \in G & (4) \\
& x_{ij} = \hat x_{ij} + |\hat x_{ij}| \, \sigma^C \sum_{c \in C} e^C_c p^C_{ijc} && \forall (i, j) \in V & (5) \\
& x_{ij} = \hat s_{ij} \, y_j \exp \left( \sigma^C \sum_{c \in C} e^C_c p^C_{ijc} \right) && \forall (i, j) \in S & (6) \\
& \sum_{a \in A} p^A_{ia} = \sum_{b \in B} p^B_{gb} = \sum_{c \in C} p^C_{ijc} = 1 && \forall i \in I, g \in G, (i, j) \in V \cup S & (7)
\end{aligned}
```

Every value in the data can have an error. The model doesn't choose the error itself but the chances of a few possible ones, and the error is their average. Before the correction, the expected chances give an average error of 0. The objective is the cross entropy, which measures how far the chances are from the expected ones. It is 0 if nothing changes.

1. The amounts that an account gets sum to its total.
2. So do the amounts that it pays.
3. The total has an error.
4. The domestic product has an error.
5. The amounts in some columns have an error.
6. In the other columns, the shares have an error. The exponential function keeps their sign.
7. The chances sum to 1.

The possible errors and their expected chances are

| | Standard error | Possible errors, in standard errors | Expected chances |
|---|---|---|---|
| Totals | 5% | -3, -2, -1, 0, 1, 2, 3 | 1/7 each |
| Domestic products | 5% | -3, -1.5, 0, 1.5, 3 | 1/162, 16/81, 48/81, 16/81, 1/162 |
| Cells | 25% | -3, 0, 3 | 1/18, 16/18, 1/18 |

**Difference from the source**

The source has more variables, for the shares, the errors and the products. They are expressions here.

## Run it

```bash
uv run python minlplib/social_accounting_matrix/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers of the table are in [data_loader.py](data_loader.py), and the possible errors are in [gamspy_model.py](gamspy_model.py).

## Results

CONOPT, GAMSPy's default solver for this model, solved it.

| Instance | Variables | Constraints | Cross entropy | Reference value | Type | Status |
|---|---|---|---|---|---|---|
| `cesam2cent`, `cesam2log` | 194 | 96 | 0.507960 | 0.507960 | Published | Locally optimal |

The two instances are the same problem. They only differ in how the logarithm is written, and `cesam2log` adds the tiny number $`10^{-8}`$ inside of it. For `cesam2log`, the best lower bound on MINLPLib is 0.507933, so the value can't be improved by much.

The table in the source didn't add up exactly at first: the row and column sums of four accounts differed by up to 45. Seven cells were then changed on purpose. Now no account adds up, and the largest difference is 793. The numbers from before this change are still in the comments of the source. The model doesn't know them:

| Cell | Data | Corrected | Before the change |
|---|---|---|---|
| Goods, from households | 6,953.3 | 6,830.3 | 6,753.3 |
| Goods, from the government | 1,564.5 | 1,673.1 | 1,764.5 |
| Goods, from public investment | 2,518.5 | 2,279.5 | 2,118.5 |
| Goods, from capital | 2,597.8 | 2,366.8 | 2,197.8 |
| Households, from factors | 6,000.0 | 6,102.6 | 6,031.3 |
| Households, from companies | 3,300.0 | 3,364.0 | 3,417.5 |
| Households, from abroad | 200.0 | 198.4 | 209.5 |

Five of the seven cells get closer to the old numbers, and two don't. The other cells change too, by up to 9.7%, because the model can't know which ones are wrong.

## Source

- **Problem:** Robinson, Cattaneo and El-Said [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`cesam2`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_cesam2.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instances [`cesam2cent`](https://www.minlplib.org/cesam2cent.html) and [`cesam2log`](https://www.minlplib.org/cesam2log.html).
2. S. Robinson, A. Cattaneo and M. El-Said, "Updating and Estimating a Social Accounting Matrix Using Cross Entropy Methods", *Economic Systems Research* 13, 1 (2001), 47-64.
