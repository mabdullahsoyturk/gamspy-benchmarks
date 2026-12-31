# Ship scheduling with tides and tugs

Large ships can only leave a shallow port when the water is high enough. With more water, a ship can have a larger draft and so more cargo. Ships need some time between each other, and tugs that help them. Choose which ships sail and when, so that they carry the most cargo.

E. Kelareva wrote this problem for the MiniZinc Challenge, and MIPLIB has some instances [1, 2].

## Formulation

**Sets**

- $`S`$: ships. $`S^{in}`$ are the incoming ships and $`S^{out}`$ the outgoing ones (`comes` and `leaves` in the code).
- $`T`$: time slots
- $`K`$: sets of tugs. The sets of a ship can be busy for different times.
- $`C`$: pairs $`(s, t)`$ in which the ship can sail: it is ready, and the draft is not 0 (`can`)

**Parameters**

- $`d_{ts}`$: largest draft of the ship in cm (`draft`)
- $`c_s`$: cargo in tonnes for each cm of the draft (`tonnes`)
- $`p_{sr}`$: slots between ship $`s`$ and ship $`r`$ if $`s`$ sails first (`separation`)
- $`n_{sk}`$: number of tugs in the set (`tugs`)
- $`b_{sk}`$: number of slots for which they are busy (`busy_time`)
- $`q_{sr}`$: for an incoming ship $`s`$ and an outgoing ship $`r`$, the number of slots after which the tugs of $`s`$ are ready for $`r`$ (`close`)
- $`N`$: number of tugs in the port (`max_tugs`)
- $`n_s = \sum_{k} n_{sk}`$: number of all tugs of the ship
- $`n^{max}`$: largest $`n_s`$ of the incoming ships (`most`)
- $`M = \sum_{s} n_s`$: tugs that all ships need together (`all_tugs`)

**Variables**

- $`x_{st} \in \{0, 1\}`$ for $`(s, t) \in C`$: 1 if the ship sails in this slot (`sail`)
- $`u_{st}`$: number of tugs that are busy with the ship (`busy`)
- $`e_r \in [0, n^{max}]`$ for $`r \in S^{out}`$: tugs of an incoming ship that are not ready yet when ship $`r`$ sails (`extra`)

**Model**

```math
\begin{aligned}
\max \quad & \sum_{(s,t) \in C} c_s d_{ts} x_{st} \\
\text{s.t.} \quad & \sum_{t : (s,t) \in C} x_{st} \le 1 && \forall s \\
& x_{st} + \sum_{\substack{t' : (r,t') \in C \\ t - p_{rs} < t' < t + p_{sr}}} x_{rt'} \le 1 && \forall s < r,\ t \\
& u_{st} = \sum_{k \in K} \sum_{t' = t - b_{sk} + 1}^{t} n_{sk} x_{st'} && \forall s, t \\
& \sum_{s \in S^{in}} u_{st} \le N && \forall t \\
& \sum_{s \in S^{out}} u_{st} \le N && \forall t \\
& \sum_{s \in S^{out}} u_{st} + e_r \le N + M (1 - x_{rt}) && \forall r \in S^{out},\ t : (r,t) \in C \\
& e_r \ge v_{srt} - n_s (1 - x_{rt}) && \forall s \in S^{in},\ r \in S^{out},\ t : (r,t) \in C \\
& e_r \le v_{srt} + n^{max} \Big(2 - x_{rt} - \sum_{t' : (s,t') \in C} x_{st'}\Big) && \forall s \in S^{in},\ r \in S^{out},\ t : (r,t) \in C
\end{aligned}
```

Here, $`v_{srt} = \sum_{t' = t - q_{sr} + 1}^{t - 1} n_s x_{st'}`$ is the number of tugs of the incoming ship $`s`$ if it sails shortly before slot $`t`$, and 0 otherwise. In the sums over $`t'`$, only the slots in which the ship can sail count.

The constraints say, in order:

1. A ship sails at most once.
2. If ship $`s`$ sails in slot $`t`$, ship $`r`$ can't sail shortly before or after it.
3. The tugs of a ship are busy for some time after it sails.
4. There are enough tugs for the incoming ships.
5. There are enough tugs for the outgoing ships.
6. There are also enough tugs when an outgoing ship sails shortly after an incoming one. Then the tugs of the incoming ship are not ready yet.
7. The last two constraints say how many tugs are not ready. All incoming ships that sail must have the same number.

The fifth constraint follows from the sixth one, because the outgoing ships only need more tugs when one of them sails. But it helps the solver.

These are the rules of the model in the MiniZinc benchmarks. The seventh one is strict. If an outgoing ship sails shortly after one incoming ship, it must also sail shortly after all other incoming ships that sail. Their tugs are only counted once.

The original has two small differences. It also applies the last two rules to ships that don't sail, because they have a time slot too. And if an incoming ship needs more tugs than the largest single set of any ship has, no outgoing ship can sail shortly after it. Our values are still the published ones.

The data also has pairs of ships that use the same berth. But in all instances, the only pair is a ship with itself. So the model doesn't need this rule.

## Run it

```bash
uv run python miplib/ship_scheduling/gamspy_model.py                 # 3Ships
uv run python miplib/ship_scheduling/gamspy_model.py 6ShipsMixed
```

The instances with three to six ships and no incoming ones fit the demo license. The code downloads them when they are first used, except for `3Ships`.

## Results

CPLEX proved all these results.

| Instance | Outgoing ships | Incoming ships | Variables | Constraints | Cargo in tonnes | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `3Ships` (`shipschedule3shipsi`) | 3 | 0 | 408 | 678 | 265,650 | 265,650 [1] | Published |
| `6ShipsMixed` (`shipschedule6shipsmixi`) | 3 | 3 | 832 | 2,934 | 301,650 | 301,650 [1] | Published |
| `8ShipsMixedUnconstr` (`shipschedule8shipsmixuci`) | 4 | 4 | 1,083 | 4,717 | 389,100 | 389,100 [1] | Published |
| `8ShipsMixed` | 4 | 4 | 1,083 | 4,717 | 407,850 | 407,850 | Proven |
| `8Ships` | 8 | 0 | 1,041 | 2,824 | 873,230 | 873,230 | Proven |

MIPLIB writes the values as negative numbers, because it only minimizes. The instance `6ShipsMixed` has 18,770 variables there, because it comes from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `ship-schedule` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/ship-schedule) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instances [`shipschedule3shipsi`](https://miplib.zib.de/instance_details_shipschedule3shipsi.html), [`shipschedule6shipsmixi`](https://miplib.zib.de/instance_details_shipschedule6shipsmixi.html) and [`shipschedule8shipsmixuci`](https://miplib.zib.de/instance_details_shipschedule8shipsmixuci.html).
2. E. Kelareva, model `ship-schedule`, 2011. It is in the MiniZinc benchmarks.
