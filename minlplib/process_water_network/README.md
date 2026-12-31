# Integrated process water network

A plant has several processes that need water. Each process adds contaminants to the water. The water can go to another process if it is clean enough, to a treatment unit, or to the river. Each treatment unit removes 95% of one contaminant. Choose the pipes, the flows and the size of the treatment units with the smallest cost in a year.

These are the instances `waternd1` and `waternd2` of MINLPLib [1].

## Formulation

**Sets**

- $`P`$: processes
- $`T`$: treatment units
- $`N = P \cup T \cup \{\text{fresh}, \text{river}\}`$: nodes
- $`(n, m) \in E`$: possible pipes. Every process and unit can get water from the fresh water and from all others, and can send it to all others and to the river.
- $`j \in J`$: contaminants

**Parameters**

- $`W_p`$: water that a process needs, in t/h (`need`)
- $`L_{nj}`$: amount of a contaminant that a process adds, in g/h. It is 0 for the treatment units (`dirt`).
- $`C_{nj}`$: most of a contaminant that is allowed in the water into a process or into the river, in ppm (`limit`). For the river, it is 10 ppm.
- $`\beta_{nj}`$: share of a contaminant that is left. It is 0.05 for the contaminant that a unit removes, and 1 otherwise (`keep`).
- $`I_t, O_t`$: investment cost and operating cost of a treatment unit
- $`M_{nm}`$: largest flow in a pipe (`max_flow`). It is the smaller need of the processes at its two ends. Between two other nodes, it is the water of all processes together.

**Variables**

- $`f_{nm} \ge 0`$: flow in t/h (`flow`)
- $`y_{nm} \in \{0, 1\}`$: 1 if the pipe is built (`build`)
- $`F_n \ge 0`$: flow through a process or a unit (`through`). It is $`W_p`$ for the processes, and at most the water of all processes together for the units.
- $`c_{nj} \ge 0`$: contaminant in the water that leaves the node, in ppm (`after`). It is 0 for the fresh water.

**Model**

```math
\begin{aligned}
\min \quad & 0.1 \sum_{t \in T} I_t (F_t + \varepsilon)^{0.7} + 0.1 \sum_{(n,m) \in E} \left( 6\, y_{nm} + 100 (f_{nm} + \varepsilon)^{0.6} \right) \\
& + 8000 \Big( \sum_{m} f_{\text{fresh},m} + \sum_{t \in T} O_t F_t + 0.006 \sum_{(n,m) \in E} f_{nm} \Big) \\
\text{s.t.} \quad & \sum_{m} f_{mn} = F_n = \sum_{m} f_{nm} && \forall n \in P \cup T \\
& F_n c_{nj} = \beta_{nj} \sum_{m} f_{mn} c_{mj} + L_{nj} && \forall n \in P \cup T,\ j \in J \\
& \sum_{m} f_{mp} c_{mj} \le C_{pj} W_p && \forall p \in P,\ j \in J \\
& \sum_{m} f_{m,\text{river}} \left( c_{mj} - C_{\text{river},j} \right) \le 0 && \forall j \in J \\
& \sum_{p \in P} L_{pj} = \sum_{t \in T} (1 - \beta_{tj}) \sum_{m} f_{mt} c_{mj} + \sum_{m} f_{m,\text{river}} c_{mj} && \forall j \in J \\
& f_{nm} \le M_{nm} y_{nm} && \forall (n, m) \in E
\end{aligned}
```

The plant runs 8,000 hours in a year, and 10% of the investment counts for each year. The second constraint is the balance of each contaminant. The fifth one is not necessary, because it follows from the others. The source has it to help the solver. A power with an exponent below 1 has no slope at 0, so the source adds the small number $`\varepsilon = 0.001`$ to each flow.

**Start values.** The model has many local solutions, and a single run of SBB often stops at a worse one. The fixed cost of a pipe is small, so the model without whole numbers is nearly the same. The code solves it from 100 random start values with CONOPT. Then it solves the real model with SBB from the best of these solutions.

## Run it

```bash
uv run python minlplib/process_water_network/gamspy_model.py             # waternd1
uv run python minlplib/process_water_network/gamspy_model.py waternd2
```

Both fit the demo license. The numbers are in the file `data_loader.py`, so there is no `instances.csv`.

## Results

| Instance | Processes | Units | Contaminants | Variables | Constraints | Cost ($ in a year) | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `waternd1` | 2 | 2 | 2 | 54 | 44 | 606,763.17 | 606,763.17 [1] | Published |
| `waternd2` | 5 | 3 | 3 | 179 | 133 | 1,062,684.48 | 1,062,685.08 [1] | Published |

SBB only finds local solutions here. For `waternd1`, several solvers on MINLPLib prove that the value is the best. For `waternd2`, the best lower bounds there (1,062,683.46 from GUROBI and 1,062,685.08 from SCIP) agree with our cost up to the tolerance of the solvers.

Our cost for `waternd2` is 0.60 $ lower. The best solution in MINLPLib has a pipe without any flow, and 0.60 $ is the fixed cost of one pipe in a year. The difference is less than a millionth of the cost, so the two values agree.

Both plants only take 40 t/h of fresh water. This is what the first process needs, because it only accepts clean water. All other processes use water again.

The source also limits the number of pipes, to 20 and 72. This is the number of all possible pipes, so we leave out this limit.

## Source

- **Problem and data:** Ahmetović and Grossmann [2]. The numbers are from their files `Ex 1a_ WaterNetwokProblem-B-Eps.gms` and `Ex_2__WaterNetwokProblem-B-Eps.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **More about the problem:** Karuppiah and Grossmann [3]. We had no access to this paper.

References:

1. MINLPLib, instances [`waternd1`](https://www.minlplib.org/waternd1.html) and [`waternd2`](https://www.minlplib.org/waternd2.html).
2. E. Ahmetović and I. E. Grossmann, "Integrated Process Water Networks Design Problem", [minlp.org, problem 101](https://www.minlp.org/library/problem/index.php?i=101) (2010).
3. R. Karuppiah and I. E. Grossmann, "Global optimization for the synthesis of integrated water systems in chemical processes", *Computers & Chemical Engineering* 30 (2006), pages 650-673.
