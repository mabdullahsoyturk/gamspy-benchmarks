# Low autocorrelated binary sequences

A sequence of +1 and -1 is compared with itself after moving it by a few places. If the two are very similar, the sequence has a high autocorrelation. Find a sequence with a low one. Such sequences are useful for radar and communication, and in physics they are a model for glass.

These are the instances `autocorr_bern` of MINLPLib [1], which are from the POLIP collection [2]. The model is by Bernasconi [3], and Liers and others [4] added the windows.

## Formulation

An instance only has two numbers, the length $`N`$ of the sequence and the length $`R`$ of a window. Each window is compared with itself, and its value is a sum of squares. All windows together give the value of the sequence.

**Sets**

- $`i \in I = \{1, \dots, N\}`$: places in the sequence
- $`w \in W = \{1, \dots, N - R + 1\}`$: windows, by their first place
- $`d \in D = \{1, \dots, R - 1\}`$: distances
- $`c \in C_d`$: whole numbers with $`|c| < R - d`$ for which $`c + R - d`$ is odd

**Variables**

- $`x_i \in \{0, 1\}`$: 1 for +1 and 0 for -1 (`plus` in the code)
- $`y_{id} \in [0, 1]`$: 1 if the places $`i`$ and $`i + d`$ have other signs (`differ`)
- $`a_{wd}`$: autocorrelation of a window at this distance (`total`)
- $`q_{wd} \ge 0`$: its square (`square`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{w \in W} \sum_{d \in D} q_{wd} \\
\text{s.t.} \quad & |x_i - x_{i+d}| \le y_{id} \le \min \{ x_i + x_{i+d},\ 2 - x_i - x_{i+d} \} && \forall i, d \text{ with } i + d \le N \\
& a_{wd} = \sum_{i=w}^{w+R-1-d} (1 - 2 y_{id}) && \forall w \in W,\ d \in D \\
& q_{wd} \ge 2 c\, a_{wd} - (c^2 - 1) && \forall w \in W,\ d \in D,\ c \in C_d
\end{aligned}
```

The constraints say, in order:

1. $`y_{id}`$ is 1 if the two signs are different, and 0 if they are the same. The code has four linear constraints for this.
2. The autocorrelation adds up the products of the signs. A product is $`1 - 2 y_{id}`$.
3. The square is at least as large as the autocorrelation says.

The third constraint needs no square. An autocorrelation with $`R - d`$ terms is odd or even like this number, so it can only be $`c - 1`$ or $`c + 1`$ and so on. The line through the squares of these two values is $`2 c\, a - (c^2 - 1)`$. All lines together are exact at every possible value, so the model is linear.

MINLPLib writes the value as a polynomial of $`x`$ and leaves out its constant. The constant is the value of a sequence with only one sign, $`(N - R + 1) \sum_{d \in D} (R - d)^2`$. The code prints both values. Changing all signs doesn't change the value, so the first one is always +1.

## Run it

```bash
uv run python minlplib/autocorrelated_sequences/gamspy_model.py                      # autocorr_bern20-05
uv run python minlplib/autocorrelated_sequences/gamspy_model.py autocorr_bern35-04
```

All instances below fit the demo license.

There is no `instances.csv`, because an instance only has two numbers. They are in [data_loader.py](data_loader.py), and they are also in the name of an instance.

## Results

GAMSPy's default solver, CPLEX, proved that all these solutions are optimal. All values are whole numbers, so a gap below 1 is enough.

| Instance | Variables | Constraints | Sum of squares | Without the constant | Reference value | Type |
|---|---|---|---|---|---|---|
| `autocorr_bern20-03` | 129 | 238 | 18 | -72 | -72 [1] | Published |
| `autocorr_bern20-05` | 218 | 504 | 64 | -416 | -416 [1] | Published |
| `autocorr_bern20-10` | 353 | 1,134 | 199 | -2,936 | -2,936 [1] | Published |
| `autocorr_bern20-15` | 363 | 1,414 | 170 | -5,920 | -5,920 | Proven |
| `autocorr_bern25-06` | 335 | 840 | 140 | -960 | -960 [1] | Published |
| `autocorr_bern35-04` | 326 | 684 | 64 | -384 | -384 [1] | Published |

**The value of `autocorr_bern20-15`**

MINLPLib lists -5,960 for this instance. But the best value is -5,920: CPLEX proves it, and the test also tries one half of all sequences of length 20. The other half only has the opposite signs. The polynomial of the source has 65 coefficients that don't agree with the definition of the problem, so it is another problem. Its least value is indeed -5,960, and the same sequence has -5,920 by the definition. For `autocorr_bern20-05` and `autocorr_bern20-10`, all coefficients agree.

## Source

- **Problem:** Bernasconi [3] and Liers and others [4]. We checked our reading with the polynomials of POLIP.
- **Data:** the instances on [POLIP](https://polip.zib.de/autocorrelated_sequences/bernasconi.20.3.php), which states no license. Only the two numbers of each instance are used.

References:

1. MINLPLib, instances [`autocorr_bern20-03`](https://www.minlplib.org/autocorr_bern20-03.html) and others.
2. [POLIP, Library for Polynomially Constrained Mixed-Integer Programming](https://polip.zib.de/).
3. J. Bernasconi, "Low autocorrelation binary sequences: statistical mechanics and configuration space analysis", *Journal de Physique* 48, 4 (1987), pages 559-567.
4. F. Liers, E. Marinari, U. Pagacz, F. Ricci-Tersenghi and V. Schmitz, "A Non-Disordered Glassy Model with a Tunable Interaction Range", *Journal of Statistical Mechanics* (2010), L05003.
