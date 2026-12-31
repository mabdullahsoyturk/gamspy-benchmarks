# Catalyst mixing

A raw material flows through a long tube that is filled with two catalysts. The first one turns the raw material into a second substance, and also turns it back again. The second one turns this substance into the product. Choose the mix of the two catalysts at every place in the tube, so that as much of the product as possible comes out.

This is problem 14 of the COPS collection [1], which takes it from von Stryk [2].

## Continuous problem

Let $`x_1(t)`$ be the amount of the raw material and $`x_2(t)`$ the amount of the second substance at place $`t`$, with $`0 \le t \le 1`$. The control $`u(t)`$ is the share of the first catalyst, between 0 and 1:

```math
\begin{aligned}
x_1' &= u \left( 10 x_2 - x_1 \right) \\
x_2' &= u \left( x_1 - 10 x_2 \right) - (1 - u)\, x_2
\end{aligned}
```

Only the raw material flows in, so $`x_1(0) = 1`$ and $`x_2(0) = 0`$. The goal is to minimize $`x_1(1) + x_2(1) - 1`$. This is the amount of the product at the end, with a minus sign.

## Formulation

The tube is divided into intervals of equal length, as time is in the [isomerization of α-pinene](../isomerization_of_alpha_pinene/README.md), with three *collocation points* in each one. The variables are the amounts at the start of each interval, and the slopes and the mix at the collocation points. The equations above must hold at these points. The shared code in [collocation.py](../../common/collocation.py) computes the weights that turn slopes into amounts.

**Sets**

- $`i \in \{0, 1, \dots, n\}`$: places in the tube. Interval $`i`$ lasts from place $`i`$ to place $`i + 1`$.
- $`c, d \in C`$: collocation points 1 to 3 of each interval
- $`s \in \{1, 2\}`$: the raw material and the second substance (`raw` and `middle` in the code)

**Parameters**

- $`w_{cd}`$, $`w_c`$: weights of the slopes, for the increase from the start of the interval to collocation point $`c`$, and to the end of the interval (`to_point` and `to_end` in the code)

**Variables**

- $`x_{is}`$: amount of substance $`s`$ at place $`i`$ (`amount` in the code)
- $`v_{ics}`$: slope of the amount of substance $`s`$ at collocation point $`c`$ of interval $`i`$ (`slope` in the code)
- $`u_{ic} \in [0, 1]`$: share of the first catalyst at this point (`mix` in the code)

**Model**

With $`x_{ics} = x_{is} + \sum_{d \in C} w_{cd}\, v_{ids}`$, the amount at a collocation point (`inside` in the code):

```math
\begin{aligned}
\min \quad & x_{n1} + x_{n2} - 1 \\
\text{s.t.} \quad & v_{ic1} = -u_{ic} \left( x_{ic1} - 10 x_{ic2} \right) && \forall i < n,\ c \in C \\
& v_{ic2} = u_{ic} \left( x_{ic1} - 10 x_{ic2} \right) - (1 - u_{ic})\, x_{ic2} && \forall i < n,\ c \in C \\
& x_{i+1,s} = x_{is} + \sum_{c \in C} w_c\, v_{ics} && \forall i < n,\ s \in \{1, 2\} \\
& x_{01} = 1, \quad x_{02} = 0
\end{aligned}
```

The model is nonlinear, and the solver looks for a local optimum. As in the report, it starts from only the second catalyst ($`u = 0`$), which changes nothing in the raw material.

## Run it

```bash
uv run python cops/catalyst_mixing/gamspy_model.py        # 80 intervals
uv run python cops/catalyst_mixing/gamspy_model.py 100
```

The first one fits the demo license, and the second one needs a full license.

COPS defines this problem in its report and has no instance files, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py), except for the amounts at the start of the tube, which are in the model.

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum for every size below.

| Intervals | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| 80 | 882 | 640 | -0.0480557 | -0.0480557 | Computed |
| 100 | 1,102 | 800 | -0.0480556 | -0.0480556 [1] | Published |
| 200 | 2,202 | 1,600 | -0.0480557 | -0.0480556 [1] | Published |

The best policy has three parts. First, only the first catalyst is used. Then comes a constant mix, with 22.7% of the first catalyst, and in the end only the second one is used. The changes are at 13.6% and 72.5% of the length. These numbers follow from the conditions for an optimal control (Pontryagin's principle), and they give an exact optimum of -0.0480557. The test computes them and compares them with the model.

In the middle part, the mix in the model's solution goes up and down around 22.7%. As the report explains, very different controls give almost the same result there.

## Source

- **Problem and data:** COPS 3.0 [1].

References:

1. E. D. Dolan, J. J. Moré and T. S. Munson, ["Benchmarking Optimization Software with COPS 3.0"](https://www.mcs.anl.gov/~more/cops/cops3.pdf), Argonne National Laboratory, Technical Report ANL/MCS-TM-273 (2004), section 14 and Table 14.2.
2. O. von Stryk, "User's guide for DIRCOL (Version 2.1): A direct collocation method for the numerical solution of optimal control problems", technical report, Technische Universität München (1999).
