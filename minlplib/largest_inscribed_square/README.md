# Largest inscribed square

A closed curve is given. Find the largest square that has all four corners on the curve.

These are the instances `inscribedsquare` of MINLPLib [1]. Toeplitz asked in 1911 if every closed curve without crossings has such a square [2]. The question is still open. The curves here may cross themselves.

## Formulation

**Sets**

- $`I = \{a, b, c, d\}`$: corners of the square, in order

**Parameters**

- $`f(t), g(t)`$: the point of the curve for an angle $`t`$ (`curve` in the code)
- $`p_i`$: 1 for $`b`$ and $`c`$, else 0 (`along`)
- $`q_i`$: 1 for $`c`$ and $`d`$, else 0 (`across`)

**Variables**

- $`t_i \in [-\pi, \pi]`$: where corner $`i`$ is on the curve (`angle`)
- $`x, y`$: position of corner $`a`$ (`x`, `y`)
- $`u, v`$: the first side goes from $`(x, y)`$ to $`(x + u, y + v)`$ (`side_x`, `side_y`)

**Model**

```math
\begin{aligned}
\max \quad & u^2 + v^2 \\
\text{s.t.} \quad & f(t_i) = x + p_i u - q_i v && \forall i \\
& g(t_i) = y + p_i v + q_i u && \forall i
\end{aligned}
```

The first side is $`(u, v)`$. A quarter turn of it is $`(-v, u)`$, which is the second side. So the four corners always form a square, and the constraints say that they are on the curve. The objective is the area.

The model has many local optima, so the start is important. The code takes 200 points on the curve and looks at each pair as a diagonal. It keeps the five largest ones for which the other two corners are nearly on the curve, too. CONOPT then starts from each of them.

## Run it

```bash
uv run python minlplib/largest_inscribed_square/gamspy_model.py                    # inscribedsquare01
uv run python minlplib/largest_inscribed_square/gamspy_model.py inscribedsquare03
```

All instances fit the demo license.

There is no `instances.csv`, because an instance is only a pair of functions. They are in [data_loader.py](data_loader.py).

## Results

All instances have 8 variables and 8 constraints. CONOPT only finds local optima, but the best ones are the same as the global optima on MINLPLib.

| Instance | Area | Reference value | Type |
|---|---|---|---|
| `inscribedsquare01` | 0.990075 | 0.99007474 [1] | Published |
| `inscribedsquare02` | 0.968015 | 0.96801458 [1] | Published |
| `inscribedsquare03` | 23.849381 | 23.84938133 [1] | Published |

## Source

- **Problem and data:** the three curves are from MINLPLib [1], which has a [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/). The instances are by Benjamin Müller and Felipe Serrano. There is no other source.

References:

1. MINLPLib, instances [`inscribedsquare01`](https://www.minlplib.org/inscribedsquare01.html), [`inscribedsquare02`](https://www.minlplib.org/inscribedsquare02.html) and [`inscribedsquare03`](https://www.minlplib.org/inscribedsquare03.html).
2. O. Toeplitz, "Über einige Aufgaben der Analysis situs", *Verhandlungen der Schweizerischen Naturforschenden Gesellschaft* 94 (1911), 197.
