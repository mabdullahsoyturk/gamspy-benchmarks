# Kissing number

How many balls can touch another ball of the same size, without overlapping each other? In two dimensions, six coins fit around a coin. This model takes a number of balls and places them around the central one so that they are as far apart as possible. If the distance is large enough, that many balls fit.

These are the instances `knp3-12`, `knp4-24` and `knp5-40` of MINLPLib [1, 2, 3]. The formulation is from a paper by Kucherenko, Belotti, Liberti and Maculan [4].

## Formulation

**Sets**

- $`i, j \in I`$: balls around the central one
- $`k \in K`$: dimensions

**Variables**

- $`x_{ik} \in [-1, 1]`$: center of the ball (`x` in the code)
- $`z \in [0, 4]`$: smallest squared distance of two centers (`distance`)

**Model**

```math
\begin{aligned}
\max \quad & z \\
\text{s.t.} \quad & \sum_{k \in K} x_{ik}^2 = 1 && \forall i \in I \\
& \sum_{k \in K} \left( x_{ik} - x_{jk} \right)^2 \ge z && \forall i, j \in I, i < j
\end{aligned}
```

Each ball has a radius of $`1/2`$, and the central one lies at 0. A ball touches it if the distance of the centers is 1, which is the first constraint. Two other balls don't overlap if the distance of their centers is at least 1. So all balls fit if $`z \ge 1`$. The source has a radius of 1 and $`4z`$ instead, which gives the same $`z`$.

The problem is nonconvex, and a solver easily gets stuck in a local optimum. The code therefore starts from 10 arrangements with random points.

If the number of balls is right, it also starts from an arrangement that has been known for a long time. It has a ball at each point where two coordinates are $`\pm 1/\sqrt{2}`$ and the others are 0. These are 12, 24 and 40 points in 3, 4 and 5 dimensions, and their smallest distance is exactly 1.

## Run it

```bash
uv run python minlplib/kissing_number/gamspy_model.py          # knp3-12
uv run python minlplib/kissing_number/gamspy_model.py knp4-24
uv run python minlplib/kissing_number/gamspy_model.py knp5-40
```

All three instances fit the demo license. An instance only consists of two numbers, which are in [data_loader.py](data_loader.py), so there is no `instances.csv`.

## Results

CONOPT, GAMSPy's default solver for this model, found these local optima:

| Instance | Dimension | Balls | Variables | Constraints | Smallest squared distance | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `knp3-12` | 3 | 12 | 37 | 78 | 1.10557 | 1.10557 [1] | Published |
| `knp4-24` | 4 | 24 | 97 | 300 | 1.00000 | 1.00000 [2] | Published |
| `knp5-40` | 5 | 40 | 201 | 820 | **1.00000** | 0.98486 [3] | Published |

- **3 dimensions:** 12 balls fit, and there is space left. The best arrangement comes from the random points. The known one isn't the best here.
- **4 dimensions:** 24 balls just fit. Without the known arrangement, the solver needs luck: of 200 random starts, 6 led to it.
- **5 dimensions:** the known arrangement is better than the value on MINLPLib, which is below 1, as if 40 balls didn't fit. The best of 200 random starts only reached 0.97673.

None of the solvers on MINLPLib came close to proving that these values are optimal: their best upper bounds are above 2.

In 3 and 4 dimensions, it is proven that no more than 12 and 24 balls fit. In 5 dimensions, nobody knows. The number is at least 40, and Mittelmann and Vallentin showed that it is at most 44 [5].

## Source

- **Problem:** Kucherenko, Belotti, Liberti and Maculan [4]. We had no access to the paper, so the problem definition is the description and the equations of the model [`knp`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_knp.html) in the GAMS Model Library, © GAMS Development Corporation.
- **Data:** there is none besides the numbers of balls and dimensions.
- **Known arrangement:** it is described as $`\mathcal{D}_5`$ by Szöllősi [6].

References:

1. MINLPLib, instance [`knp3-12`](https://www.minlplib.org/knp3-12.html).
2. MINLPLib, instance [`knp4-24`](https://www.minlplib.org/knp4-24.html).
3. MINLPLib, instance [`knp5-40`](https://www.minlplib.org/knp5-40.html).
4. S. Kucherenko, P. Belotti, L. Liberti and N. Maculan, "New formulations for the Kissing Number Problem", *Discrete Applied Mathematics* 155, 14 (2007), pages 1837-1841.
5. H. D. Mittelmann and F. Vallentin, "High-Accuracy Semidefinite Programming Bounds for Kissing Numbers", *Experimental Mathematics* 19, 2 (2010), pages 175-179. [arXiv](https://arxiv.org/abs/0902.1105)
6. F. Szöllősi, "A note on five dimensional kissing arrangements" (2023). [arXiv](https://arxiv.org/abs/2301.08272)
