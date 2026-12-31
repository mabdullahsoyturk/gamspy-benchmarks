# Tournament breaks

In a sports tournament, each team plays once against each other team. The schedule says who plays whom in each round, but not where. One of the two teams plays at home. If a team plays two games in a row at home, or two in a row away, this is a break. Choose the home teams so that there are as few breaks as possible.

These are the instances `sporttournament` of MINLPLib [1], which are from the POLIP collection [2]. The problem is from a paper by Elf, Jünger and Rinaldi [3].

## Formulation

**Sets**

- $`T`$: teams
- $`R = \{1, \dots, |T| - 1\}`$: rounds
- $`G`$: games $`(i, j, r)`$ of teams $`i < j`$ in round $`r`$ (`game` in the code)

**Variables**

- $`h_{ir} \in \{0, 1\}`$: 1 if the team plays at home (`home`)
- $`b_{ir} \ge 0`$: 1 if there is a break after the round (`is_break`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in T} \sum_{r < |R|} b_{ir} \\
\text{s.t.} \quad & h_{ir} + h_{jr} = 1 && \forall (i, j, r) \in G \\
& b_{ir} \ge h_{ir} + h_{i,r+1} - 1 && \forall i \in T,\ r < |R| \\
& b_{ir} \ge 1 - h_{ir} - h_{i,r+1} && \forall i \in T,\ r < |R|
\end{aligned}
```

The first constraint says that one of the two teams plays at home. The others count two home games and two away games in a row as a break.

The number of breaks is always even. In each round, half of the teams play at home. So between two rounds, as many teams change from home to away as from away to home, and the number of teams is even. That's why a gap below 2 proves that a solution is optimal. Swapping all places doesn't change the breaks, so team 1 always starts at home.

**The value on MINLPLib**

MINLPLib has a maximum cut problem instead. Its graph has a node for each game, and an edge for each two games in a row of a team. There are $`|T| (|T| - 2)`$ edges. The weight of an edge is -1 if the team has the lower number in one of the two games and the higher number in the other one, and 1 otherwise. With $`B`$ breaks and $`M`$ negative edges, the value of the cut is $`|T| (|T| - 2) - B - M`$. The code prints both numbers.

## Run it

```bash
uv run python minlplib/tournament_breaks/gamspy_model.py                    # sporttournament10
uv run python minlplib/tournament_breaks/gamspy_model.py sporttournament16
```

All instances below fit the demo license.

There is no `instances.csv`. The schedules are in [data/schedules.csv](data/schedules.csv).

## Results

GAMSPy's default solver, CPLEX, proved that all these solutions are optimal.

| Instance | Teams | Variables | Constraints | Breaks | Maximum cut | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `sporttournament06` | 6 | 54 | 63 | 4 | 12 | 12 [1] | Published |
| `sporttournament08` | 8 | 104 | 124 | 8 | 24 | 24 [1] | Published |
| `sporttournament10` | 10 | 170 | 205 | 12 | 44 | 44 [1] | Published |
| `sporttournament12` | 12 | 252 | 306 | 16 | 68 | 68 [1] | Published |
| `sporttournament14` | 14 | 350 | 427 | 24 | 96 | 96 [1] | Published |
| `sporttournament16` | 16 | 464 | 568 | 30 | 130 | 130 [1] | Published |

The reference values belong to the maximum cut. MINLPLib has instances with up to 50 teams, and the largest ones are still open.

## Source

- **Problem:** Elf, Jünger and Rinaldi [3] and the description on POLIP [2].
- **Data:** the files [`sched-6-4711`](https://polip.zib.de/maxcut/sched-6-4711.php) to `sched-16-4711` on POLIP, which states no license. Only the schedules in their comments are used here.

References:

1. MINLPLib, instances [`sporttournament06`](https://www.minlplib.org/sporttournament06.html) to [`sporttournament16`](https://www.minlplib.org/sporttournament16.html).
2. [POLIP, Library for Polynomially Constrained Mixed-Integer Programming](https://polip.zib.de/).
3. M. Elf, M. Jünger and G. Rinaldi, "Minimizing breaks by maximizing cuts", *Operations Research Letters* 31, 5 (2003), pages 343-349.
