# Shortest program for a linear function

A program computes a linear function of its inputs, such as $`-4 p_1 + 4 p_2`$. Each line can only add two values or change the sign of one value. A value is an input or the result of an earlier line. Find a program with the fewest lines.

For example, this program needs four lines:

```
x1 = -p1
x2 = x1 + p2
x3 = x2 + x2
x4 = x3 + x3
```

J.-N. Monette wrote this problem for the MiniZinc benchmarks, and MIPLIB has some instances [1, 2].

## Formulation

The model is for a given number of lines. Each value is a linear function of the inputs, so the model works with its coefficients.

**Sets**

- $`P`$: inputs
- $`R`$: lines
- $`V = P \cup R`$: values, first the inputs and then the lines. $`V_r`$ are the ones before line $`r`$ (`earlier` in the code).
- $`S = \{1, 2\}`$: first and second operand of a line

**Parameters**

- $`c_p`$: coefficients of the function (`target`)
- $`L_v`$: largest possible coefficient of a value (`largest`). It is 1 for an input and $`2^n`$ for line $`n`$, because a line can at most double it.

**Variables**

- $`x_{rsv} \in \{0, 1\}`$: 1 if value $`v \in V_r`$ is this operand of the line (`take`)
- $`m_r \in \{0, 1\}`$: 1 if the line changes a sign, 0 if it adds two values (`minus`)
- $`a_{vp}`$: coefficient of the input in a value (`value`). For an input, it is 1 for itself and 0 for the others. For the last line, it is $`c_p`$.
- $`b_{rsp} \in [-L_r, L_r]`$: coefficient of the input in an operand (`operand`)

**Model**

```math
\begin{aligned}
& \sum_{v \in V_r} x_{r1v} = 1 && \forall r \\
& \sum_{v \in V_r} x_{r2v} = 1 - m_r && \forall r \\
& |b_{rsp} - a_{vp}| \le (L_r + L_v) (1 - x_{rsv}) && \forall r, s, v \in V_r, p \\
& a_{rp} = b_{r1p} + b_{r2p} && \forall r, p \\
& |a_{rp} + b_{r1p}| \le 2 L_r (1 - m_r) && \forall r, p \\
& \sum_{q \in R : r \in V_q} \sum_{s \in S} x_{qsr} \ge 1 && \forall r \text{ but the last} \\
& \sum_{v \in V_r} \text{ord}(v) \, x_{r2v} \le \sum_{v \in V_r} \text{ord}(v) \, x_{r1v} && \forall r
\end{aligned}
```

Each absolute value is two linear constraints in the code. The constraints say, in order:

1. Each line has a first operand.
2. It has a second one if it adds two values.
3. An operand has the coefficients of the value that is taken.
4. The result of a line is the sum of its operands. If the line changes a sign, the second operand is free, so this is always possible.
5. If the line changes a sign, the result is minus the first operand.
6. Each line is used later. Otherwise, a shorter program would do the same.
7. The first operand is not earlier than the second one, because the order doesn't matter in a sum.

There is no objective, because every solution is good. The code starts with one line, and adds one as long as there is no solution.

The model in the MiniZinc benchmarks compares the results for a few test values of the inputs instead. Then a wrong program could pass by chance.

## Run it

```bash
uv run python miplib/linear_to_program/gamspy_model.py           # l2p1
uv run python miplib/linear_to_program/gamspy_model.py l2p12
```

All instances below fit the demo license.

## Results

CPLEX proved that there is no shorter program.

| Instance | Function | Variables | Constraints | Lines | Reference value | Type |
|---|---|---|---|---|---|---|
| `l2p1` (`l2p1i`) | $`22 p_1`$ | 67 | 125 | 6 | 6 [1] | Published |
| `l2p2` (`l2p2i`) | $`61 p_1`$ | 105 | 199 | 8 | 8 [1] | Published |
| `l2p12` | $`-4 p_1 + 4 p_2`$ | 60 | 151 | 4 | 4 [1] | Published |

The sizes are the ones of the last model. MIPLIB counts the inputs and the lines together, starting from 0. So its value for `l2p12` is 5: the inputs are 0 and 1, and the last line is 5.

With one input and without changes of the sign, such a program is also known as an addition chain.

## Source

- **Problem and data:** the problem `l2p` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/l2p) [2], with an [MIT license](DATA_LICENSE). All files are in the [data](data/) folder, and [instances.csv](instances.csv) has their sources.

References:

1. MIPLIB 2017, instances [`l2p1i`](https://miplib.zib.de/instance_details_l2p1i.html), [`l2p2i`](https://miplib.zib.de/instance_details_l2p2i.html) and [`l2p12`](https://miplib.zib.de/instance_details_l2p12.html).
2. J.-N. Monette, model `l2p`, MiniZinc Challenge 2013.
