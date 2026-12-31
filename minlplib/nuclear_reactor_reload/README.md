# Nuclear reactor reload pattern

The core of a nuclear reactor holds fuel bundles in a grid of nodes. Each bundle stays in the core for several cycles. After each cycle, the oldest bundles leave, fresh ones come in, and all others move to new nodes. Decide where each bundle goes, so that the core is as reactive as possible at the end of the cycle, and no node produces too much power.

The model looks at the *equilibrium cycle*: every cycle uses the same pattern, so a bundle starts a cycle in the state in which it ended the cycle before. These are the instances `nuclearva` and `nuclear25` of MINLPLib [1], from the MacMINLP collection [2], after the paper by A. J. Quist and others [3].

## Formulation

**Sets**

- $`i, j \in I`$: nodes of the core (`i`, `j`)
- $`a \in A`$: age of a bundle, in cycles (`a`). Bundles of age 1 are fresh.
- $`b \in B`$: trajectories (`b`). The bundle of age $`a`$ in trajectory $`b`$ is, one cycle later, the bundle of age $`a + 1`$ in the same trajectory. So there are $`|A| \cdot |B|`$ bundles.
- $`t \in T`$: points in time in the cycle, the first and the last included (`t`)
- $`P`$: pairs of half nodes on the diagonal (`pair`). The core is symmetric, so a node on the diagonal holds half a bundle, and its partner holds the other half.

**Parameters**

- $`G_{ij}`$: how much the neutrons made in node $`j`$ add to the flux in node $`i`$ (`share`)
- $`v_i`$: size of a node: 0.5 for a half node, else 1 (`size`)
- $`k^{\mathrm{fresh}}`$: multiplication factor of fresh fuel (1.2)
- $`\lambda`$: loss of the factor in one step, per unit of power density: $`\alpha \, P_c \, \Delta t`$ with $`\alpha = 6 \cdot 10^{-6}`$, $`P_c = 364`$ (`conspw` in the source) and a step of $`\Delta t = 350/(|T| - 1)`$, where 350 is the length of the cycle (`loss`)
- $`f`$: most power density of a node, compared with the mean (2)

**Variables**

- $`x_{iab} \in \{0, 1\}`$: 1 if node $`i`$ holds the bundle of age $`a`$ in trajectory $`b`$ (`place`)
- $`k_{it} \ge 0`$: multiplication factor of the bundle in node $`i`$, called k infinity: how many neutrons the fuel makes for each one that it absorbs (`factor`)
- $`\phi_{it} \ge 0`$: neutron flux in node $`i`$ (`flux`). The power density of the node is $`k_{it} \phi_{it}`$.
- $`\kappa_t \ge 0`$: multiplication factor of the whole core, called k effective (`reactivity`)
- $`d_{ab} \ge 0`$: factor of the bundle at the end of the cycle (`discharged`)

**Model**

```math
\begin{aligned}
\max \quad & \kappa_{\text{last}} \\
\text{s.t.} \quad & \sum_i v_i \, x_{iab} = 1 && \forall a, b \\
& \sum_{a, b} x_{iab} = 1 && \forall i \\
& x_{iab} = x_{jab} && \forall (i, j) \in P, a, b \\
& d_{ab} = \sum_i v_i \, x_{iab} \, k_{i,\text{last}} && \forall a, b \\
& k_{i,\text{first}} = \sum_{a > 1,\, b} x_{iab} \, d_{a-1,b} + k^{\mathrm{fresh}} \sum_b x_{i1b} && \forall i \\
& \sum_j G_{ij} \, k_{jt} \, \phi_{jt} = \kappa_t \, \phi_{it} && \forall i, t \\
& k_{i,t+1} = k_{it} - \lambda \, k_{it} \, \phi_{it} && \forall i, t < \text{last} \\
& \sum_i v_i \, k_{it} \, \phi_{it} = 1 && \forall t \\
& k_{it} \, \phi_{it} \le f \Big/ \sum_j v_j && \forall i, t
\end{aligned}
```

Each bundle is in one node, or in a pair of half nodes, and each node holds one bundle. A bundle starts the cycle with the factor that it had at the end of the cycle before, when it was one cycle younger; a fresh bundle starts with the factor of new fuel. At each point in time, the flux is an eigenvector of the matrix $`G_{ij} k_{jt}`$, and $`\kappa_t`$ is its eigenvalue. The fuel burns in proportion to its power density. The total power is 1, and no node may have more than $`f`$ times the mean power density.

The products of variables make the problem nonconvex. The source writes the start of the cycle with one product of three variables, $`x_{iab} \, x_{j,a-1,b} \, k_{j,\text{last}}`$. We use the helper $`d_{ab}`$ instead, as MINLPLib does in `nuclearva`.

## Solution method

SBB, with CONOPT for each node of its search tree, finds a first pattern within half a minute. Then `PatternSearch` improves it. For a fixed pattern, the rest of the model only describes the cycle, and CONOPT solves it in a fraction of a second. The search swaps the bundles of two nodes (a pair of half nodes moves together) and keeps a swap if it raises $`\kappa`$, until no swap helps. Optional rounds then start it again from the best pattern after two random swaps, with a fixed seed.

## Run it

```bash
uv run python minlplib/nuclear_reactor_reload/gamspy_model.py                       # c-reload-14a
uv run python minlplib/nuclear_reactor_reload/gamspy_model.py c-reload-14a 20       # with 20 rounds
uv run python minlplib/nuclear_reactor_reload/gamspy_model.py c-reload-q-25         # 25 nodes
uv run python minlplib/nuclear_reactor_reload/gamspy_model.py c-reload-q-25 10000 1770   # about 30 minutes in all
```

The second argument is the number of rounds after the first local search (default 0). With a third argument, no round starts later than that many seconds after SBB has ended. The program prints $`\kappa`$ at the end of the cycle and the bundle in each node. `c-reload-q-25` needs a full license.

## Results

MINLPLib minimizes $`-\kappa`$, so its values have the other sign.

| Instance | Variables | Constraints | k effective | Reference value | Type | Solver | Status |
|---|---|---|---|---|---|---|---|
| `c-reload-14a` (`nuclearva`) | 354 | 320 | 1.01431 | 1.01423 [1] | Published | SBB, CONOPT | Local search, 20 rounds |
| `c-reload-q-25` (`nuclear25`) | 1,058 | 683 | 1.12056 | 1.12066 [1] | Published | SBB, CONOPT | Local search, 30 minutes |

For `c-reload-14a`, the table shows the result of 20 rounds with seed 1 (`gamspy_model.py c-reload-14a 20`): 1.0143096. Without rounds, the search finds 1.0142745 in about half a minute, which the test compares with the value of MINLPLib. Both are above the best value on MINLPLib. MINLPLib also lists 1.01423116 as a bound from LINDO, which would mean that no pattern is better. That bound is wrong: our best pattern, fixed in MINLPLib's own GAMS file of `nuclearva`, gives the same 1.0143096 with CONOPT. The test `test_best_pattern` checks this pattern.

For `c-reload-q-25`, the search ran with seed 1 and the last command above: SBB, the first local search and the rounds took about 30 minutes together. How many rounds fit into that time depends on the computer. It ended 0.009% below the best value on MINLPLib. Without rounds, it finds 1.1204375, 0.02% below, so its test only asks for at least 1.1200. No solver proves a useful bound for these instances, so all values are local optima.

Our model has 3 variables and 3 constraints more than `nuclearva`: it also computes `discharged` for the oldest bundles, which leave the core. `nuclear25` also leaves out `discharged` for the oldest bundles (5 variables and 5 constraints), but it adds a continuous copy of each of its 625 binary variables, with one equation for each copy. So it has 620 more variables and 620 more constraints than ours: 1,678 and 1,303.

The tests check each pattern without the model: they find the equilibrium cycle of the pattern by repeating the cycle until it settles, with the eigenvector of $`G_{ij} k_{jt}`$ at each step, and compare $`\kappa`$ and the power of each node.

MINLPLib has more instances from this source. `nuclear14` has 24 nodes and 8 steps (576 binary variables), although its page names `c-reload-14a.dat`; its data isn't included here, nor are the other instances.

## Source

- **Problem and data:** [`c-reload.mod`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/c-reload.mod) with [`c-reload-14a.dat`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/c-reload-14a.dat), and [`c-reload-q.mod`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/c-reload-q.mod) with [`c-reload-q-25.dat`](https://www.mcs.anl.gov/~leyffer/MacMINLP/problems/c-reload-q-25.dat), of MacMINLP [2], a collection by Sven Leyffer, which states no license. Only the numbers and the definition of the problem are used here. The site refused automated downloads, and the files were downloaded by hand in December 2026.
- **The two instances** have the same formulation. In `c-reload-q.mod` all nodes are whole, so $`v_i = 1`$ and there are no pairs of half nodes.

References:

1. MINLPLib, instances [`nuclearva`](https://www.minlplib.org/nuclearva.html) and [`nuclear25`](https://www.minlplib.org/nuclear25.html).
2. S. Leyffer, [*MacMINLP: AMPL collection of mixed integer nonlinear programs*](https://www.mcs.anl.gov/~leyffer/MacMINLP/). It has moved to [wiki.mcs.anl.gov/leyffer/index.php/MacMINLP](https://wiki.mcs.anl.gov/leyffer/index.php/MacMINLP).
3. A. J. Quist, R. van Geemert, J. E. Hoogenboom, T. Illés, E. de Klerk, C. Roos and T. Terlaky, "Finding optimal nuclear reactor core reload patterns using nonlinear optimization and search heuristics", *Engineering Optimization* 32(2), pp. 143-176 (1999).
