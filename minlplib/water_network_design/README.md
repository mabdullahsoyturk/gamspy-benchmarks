# Water distribution network design

Pipes bring water from reservoirs to all parts of a city. A wide pipe costs more than a narrow one, but the water loses less pressure in it. Choose the diameters of the pipes, so that each place gets enough water at a sufficient pressure and the total cost is as low as possible.

There are two versions of this problem, and both are on MINLPLib [1]:

- **With pumps:** a city in Indonesia has two reservoirs with pumps. A pipe can have any diameter, and pumping costs money every year. This is the instance `water`.
- **Without pumps:** the water flows down from one source, and only pipes with certain diameters can be bought. These are the instances `waternd_shamir` and `waternd_hanoi`, by Bragalli and others [2].

## Formulation

**Sets**

- $`n \in N`$: places
- $`R \subset N`$: reservoirs
- $`p \in P`$: pipes. Pipe $`p`$ goes from place $`a_p`$ to $`b_p`$ (`ends` in the code).
- $`k \in K`$: sizes of pipes that can be bought

**Parameters**

- $`D_n`$: demand of a place (`demand`)
- $`L_p`$: length of a pipe (`length`)
- $`\underline{h}_n, \overline{h}_n`$: least and most head of a place (`least_head`, or `lowest` and `highest`). The head is the height plus the pressure, both in meters.

**Variables**

- $`q_p`$: flow in a pipe. It is negative if the water goes from $`b_p`$ to $`a_p`$ (`flow`).
- $`h_n`$: head (`head`)

**With pumps**

There are three more parameters for each reservoir, the most supply $`S_n`$ (`supply`), the cost of water $`w_n`$ (`water_cost`) and the cost of pumping $`e_n`$ (`pump_cost`). The variables are the supply $`s_n \ge 0`$ (`pumped`) and the diameter $`d_p`$ of a pipe (`diameter`), from 0.15 to 2 meters.

```math
\begin{aligned}
\min \quad & \frac{1}{0.1} \sum_{n \in R} s_n \left( w_n + e_n (h_n - \underline{h}_n) \right) + 0.069 \sum_{p \in P} L_p d_p^{1.29} \\
\text{s.t.} \quad & \sum_{p : b_p = n} q_p + s_n = \sum_{p : a_p = n} q_p + D_n && \forall n \in N \\
& h_{a_p} - h_{b_p} = 0.00103 \, L_p \frac{q_p |q_p|}{d_p^{5.33}} && \forall p \in P \\
& h_n \ge \underline{h}_n && \forall n \in N \\
& s_n \le S_n && \forall n \in R
\end{aligned}
```

The objective is the cost of water and pumping plus the cost of the pipes. The first part is paid every year. With an interest rate of 10 %, this is worth ten times as much as a single payment.

The constraints say that no water gets lost, and that it loses pressure in a pipe. The pressure of a customer must be at least 7.5 meters, plus 5 for each cubic meter per second that the customer uses. For all places that aren't reservoirs, $`s_n`$ is 0.

**Without pumps**

Each pipe has a roughness $`r_p`$ (`roughness`) and a limit $`\overline{v}_p`$ for the speed of the water (`most_speed`). A size has a diameter $`d_k`$ (`diameter`) and a cost $`c_k`$ per meter (`cost`). The variable $`x_{pk} \in \{0, 1\}`$ is 1 if the pipe has this size (`choose`).

```math
\begin{aligned}
\min \quad & \sum_{p \in P} \sum_{k \in K} c_k L_p x_{pk} \\
\text{s.t.} \quad & \sum_{k \in K} x_{pk} = 1 && \forall p \in P \\
& \sum_{p : b_p = n} q_p = \sum_{p : a_p = n} q_p + D_n && \forall n \in N \setminus R \\
& h_{a_p} - h_{b_p} = 10.7 \, L_p \, \text{sign}(q_p) \left( \frac{|q_p|}{r_p} \right)^{1.852} \sum_{k \in K} \frac{x_{pk}}{d_k^{4.87}} && \forall p \in P \\
& |q_p| \le \overline{v}_p \sum_{k \in K} \frac{\pi}{4} d_k^2 x_{pk} && \forall p \in P \\
& \underline{h}_n \le h_n \le \overline{h}_n && \forall n \in N
\end{aligned}
```

Each pipe has one size. The loss of pressure follows the formula of Hazen and Williams, and the speed of the water is limited. The head of the source is given. The code also limits each flow to the whole demand, which is always true with one source.

A narrow pipe loses far more pressure than a wide one. If the solver takes 0.99999 instead of 1 for a size, the rest can change the pressure a lot. The code therefore asks for exact values.

**Search**

Both models are nonconvex, with many local optima. The code solves the model, changes the best solution at random, and solves the model again from there. It does this up to 30 times for `water`, 20 times for `shamir` and 10 times for `hanoi`.

- For `water`, the flows and diameters change a little.
- For the other networks, only the flows change, but much more. The sizes start again from the middle. For `hanoi`, some of these solves end without a solution, and GAMSPy prints a warning. This is no problem, because the best solution is kept.

## Run it

```bash
uv run python minlplib/water_network_design/gamspy_model.py
```

This solves `water`. Add `shamir` or `hanoi` for the other networks. All of them fit the demo license.

The numbers of `water` are in [data_loader.py](data_loader.py), and those of the other networks in the folder [data](data), so there is no `instances.csv`.

## Results

GAMSPy's default solvers found these solutions, CONOPT for `water` and SBB for the others. They can't prove that they are optimal, but nobody has published better ones on MINLPLib.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `water` | 38 | 22 | 904.902 | 904.902 [1] | Published |
| `waternd_shamir` | 127 | 38 | 419,000 | 419,000 [1] | Published |
| `waternd_hanoi` | 270 | 167 | 6,109,620.9 | 6,109,620.9 [1] | Published |

The lower bounds on MINLPLib are 670.36 for `water` and 5,809,007.70 for `waternd_hanoi`.

In the best solution of `water`, the reservoir in the north-west supplies as much as it can, 2.5 cubic meters per second, and the one in the east only 0.77. Seven of the 14 pipes have the least diameter and carry almost no water.

MINLPLib has more instances of both kinds. For example, `waterx` adds the sum of all flows to the cost of `water`, and the University of Bologna also has larger networks.

## Source

- **Problem with pumps:** Brooke, Drud and Meeraus [3] and Drud and Rosenborg [4]. We had no access to them, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data with pumps:** the model [`water`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_water.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.
- **Problem and data without pumps:** Bragalli and others [2]. The data is on the [page of the University of Bologna](https://site.unibo.it/operations-research/en/research/library-of-codes-and-instances-1), which states no license. It only names the formula of Hazen and Williams for the loss of pressure. We use the common values 10.7, 1.852 and 4.87 for its three numbers, and they agree with the file of `waternd_shamir` on MINLPLib.

References:

1. MINLPLib, instances [`water`](https://www.minlplib.org/water.html), [`waternd_shamir`](https://www.minlplib.org/waternd_shamir.html) and [`waternd_hanoi`](https://www.minlplib.org/waternd_hanoi.html).
2. C. Bragalli, C. D'Ambrosio, J. Lee, A. Lodi and P. Toth, "On the Optimal Design of Water Distribution Networks: a Practical MINLP Approach", *Optimization and Engineering* 13 (2012), pages 219-246.
3. A. Brooke, A. S. Drud and A. Meeraus, "Modeling Systems and Nonlinear Programming in a Research Environment", in R. Ragavan and S. M. Rohde (editors), *Computers in Engineering*, volume III, ACME (1985).
4. A. S. Drud and A. Rosenborg, "Dimensioning Water Distribution Networks", master's thesis, Technical University of Denmark (1973, in Danish).
