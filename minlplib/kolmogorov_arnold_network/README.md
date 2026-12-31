# Optimization over a trained Kolmogorov-Arnold network

A Kolmogorov-Arnold network is a neural network whose activation functions are learned from data. Each one is a sum of a fixed base function and a spline. Find the inputs of a trained network that give the smallest output.

This problem is also in MINLPLib, as the instances `kan` [1]. The networks and the idea to solve this with an optimization model are from Karia, Lastrucci and Schweidtmann [2].

## Formulation

**Sets**

- $`N`$: nodes. $`N_1`$ are the ones for the inputs (`first` in the code), and $`o`$ is the output.
- $`A`$: activations. Each one goes from node $`s(a)`$ (`leaves`) to a node in the next layer. $`A_n`$ are the ones that end at node $`n`$ (`enters`).
- $`P`$: pieces of a spline between two knots

**Parameters**

- $`l_n, u_n`$: limits of the scaled inputs
- $`d_n`$: bias, which is added at a node (`bias`)
- $`w_a`$: factor of the base function (`base`)
- $`t_{ap}, h_{ap}`$: start and length of a piece (`start`, `length`)
- $`c^0_{ap}, …, c^3_{ap}`$: coefficients of the spline in a piece (`c0` to `c3`)
- $`\mu, \sigma`$: mean and deviation that scale the output

**Variables**

- $`x_n`$: value of a node (`value`)
- $`r_a`$: result of an activation (`result`)
- $`y_{ap} \in \{0, 1\}`$: 1 if the value is in this piece (`use`)
- $`z_{ap} \ge 0`$: position in the piece that is used, from 0 at its start to 1 at its end (`share`)

**Model**

```math
\begin{aligned}
\min \quad & \mu + \sigma x_o \\
\text{s.t.} \quad & \sum_{p \in P} y_{ap} = 1 && \forall a \\
& x_{s(a)} = \sum_{p \in P} (t_{ap} y_{ap} + h_{ap} z_{ap}) && \forall a \\
& z_{ap} \le y_{ap} && \forall a, p \\
& r_a = w_a \frac{x_{s(a)}}{1 + e^{-x_{s(a)}}} + \sum_{p \in P} (c^0_{ap} y_{ap} + c^1_{ap} z_{ap} + c^2_{ap} z_{ap}^2 + c^3_{ap} z_{ap}^3) && \forall a \\
& x_n = d_n + \sum_{a \in A_n} r_a && \forall n \in N \setminus N_1 \\
& l_n \le x_n \le u_n && \forall n \in N_1
\end{aligned}
```

The constraints say, in order:

1. The value is in one piece of the spline.
2. The start of this piece and the position in it give the value.
3. The other pieces have the position 0.
4. The result is the sum of the base function and the spline. In each piece, the spline is a polynomial.
5. A node adds the bias and the results of its activations.
6. The inputs are within their limits.

The paper [2] has variables for the basis functions of the splines instead. Here, the loader computes the polynomials from these functions, so the model is smaller.

The code solves the model from 20 random inputs. From each of them, it goes down step by step:

1. The pieces that belong to the current values are fixed, and SBB solves the model. This is a problem without binary variables.
2. If a value is now at the end of its piece, it goes on in the next piece. This stops when it doesn't help anymore.

## Run it

```bash
uv run python minlplib/kolmogorov_arnold_network/gamspy_model.py           # Peaks_H1_N2_G3
uv run python minlplib/kolmogorov_arnold_network/gamspy_model.py R5_H1_N8
```

The first instance fits the demo license, and the second one needs a full license. The code downloads all other instances when they are first used.

The names say which function the network learned: `Peaks` has two inputs, and `R3`, `R5` and `R10` are Rosenbrock's function with 3, 5 and 10 inputs. `H` is the number of hidden layers, `N` the number of nodes in each of them, and `G` the number of pieces in the range of the training data.

## Results

These are all the networks that are in MINLPLib, too:

| Instance | Variables | Constraints | Output | Reference value | Type |
|---|---|---|---|---|---|
| `Peaks_H1_N2_G3` | 119 | 75 | -3.724438 | -3.724300 [1] | Published |
| `Peaks_H1_N2_G24` | 371 | 201 | -5.195909 | -5.195665 [1] | Published |
| `Peaks_H1_N5` | 653 | 366 | -6.553203 | -6.553109 [1] | Published |
| `R3_H1_N3` | 451 | 256 | -0.014779 | -0.013655 [1] | Published |
| `R3_H1_N4` | 600 | 341 | 0.002781 | 0.002781 [1] | Published |
| `R3_H1_N5` | 749 | 426 | -0.011043 | -0.011043 [1] | Published |
| `R3_H1_N9` | 1,345 | 766 | 0.012964 | 0.012964 [1] | Published |
| `R5_H1_N3` | 459 | 274 | -262.864226 | -262.305899 [1] | Published |
| `R5_H1_N5` | 761 | 456 | 0.272583 | 0.272655 [1] | Published |
| `R5_H1_N8` | 1,214 | 729 | 0.069328 | 0.360621 [1] | Published |

We computed the output of each network again for these inputs, without the model. For `Peaks_H1_N2_G3`, a test also compares it with the outputs for a fine grid of inputs.

Seven of these outputs are smaller than the ones on MINLPLib. One reason is that MINLPLib's models limit the output and the values of the nodes to the ranges that they had for the training data. For `Peaks_H1_N2_G3`, `Peaks_H1_N2_G24` and `R3_H1_N3`, MINLPLib's best value is exactly the limit of the output, but other inputs give a smaller output.

The inputs of the `Peaks` networks are between -3 and 3, as in the paper, and the others are between -2.048 and 2.048. MINLPLib's file of `Peaks_H1_N2_G3` has the second limits, too, but all our solutions are within them.

SBB only finds local optima here. A global solver can prove the smallest output of the small networks.

The value of a node can't be outside the knots of the splines that start there. The paper is stricter and only allows the range of the training data.

## Source

- **Problem and data:** the [networks](https://github.com/process-intelligence-research/optimization-over-KANs/tree/d917dcd595d455759c9501dfc118b9acd308a88f/models/kan) of Karia, Lastrucci and Schweidtmann [2], which have an [MIT license](DATA_LICENSE), © 2025 Process Intelligence Research.

References:

1. MINLPLib, instances [`kan_peaks_h1_n2_g3`](https://www.minlplib.org/kan_peaks_h1_n2_g3.html), [`kan_r5_h1_n8`](https://www.minlplib.org/kan_r5_h1_n8.html) and others.
2. T. Karia, G. Lastrucci and A. M. Schweidtmann, ["Deterministic global optimization over trained Kolmogorov Arnold networks"](https://arxiv.org/abs/2503.02807), 2025.
