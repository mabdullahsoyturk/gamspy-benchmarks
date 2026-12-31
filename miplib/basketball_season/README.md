# Basketball season schedule

Nine college teams play a season with 18 rounds. Each team plays twice against each other team, once at home and once away. In each round, one team has no game, which is called a bye. Many rules say which orders of games are allowed. Find a schedule that follows all of them.

G. L. Nemhauser and M. A. Trick made the schedule of the Atlantic Coast Conference for the season 1997/98 [1]. J. P. Walser wrote the same problem as one integer program [2], and three of his instances are in MIPLIB [3, 4, 5]. There is no objective.

## The rules

Odd rounds are on weekdays, and even rounds are on weekends.

| Rule | All days | Only weekends | Instances |
|---|---|---|---|
| Not only games away in | 3 rounds in a row | 3 weekends in a row | all |
| Not only home games in | 3 rounds in a row | 3 weekends in a row | all |
| At least one home game in | 4 rounds in a row | 4 weekends in a row | all |
| At least one game away in | 5 rounds in a row | 4 weekends in a row | all |

These rules are only in some instances:

| Rule | Instances |
|---|---|
| The rounds are in fixed pairs. The second round of a pair has the games of the first one at the other places. For example, round 8 has the games of round 1. | `tight4`, `tight5` |
| No team plays away in both of the last two rounds. | `tight4`, `tight5` |
| On the nine weekends, each team has 4 home games, 4 games away and 1 bye. | `tight4`, `tight5` |
| A team plays away on at most 3 of the first 5 weekends. | `tight4`, `tight5` |
| No other team plays away against Duke and UNC in two rounds in a row. | `tight5` |
| No other team has three games in a row against teams from Duke, UNC and Wake. | `tight5` |
| At least 3 of 4 important games are in the last round. | `tight5` |
| Wake and GT both play against Duke and UNC at least once in the last 8 rounds. | `tight5` |
| Some games and byes are given. For example, Duke plays at UNC in round 11. | `tight5` |

[data_loader.py](data_loader.py) has all numbers and all given games.

## Formulation

**Sets**

- $`I`$: teams
- $`T = \{1, \dots, 18\}`$: rounds. $`E \subset T`$ are the weekends (`weekend`).
- $`W^A`$, $`W^H`$, $`W^{\bar{H}}`$, $`W^{\bar{A}}`$: windows for the four rules in the first table. A window is a set of rounds in a row, or of weekends in a row (`within`).
- $`L`$: pairs of rounds $`(t, r)`$ with the same games at the other places (`later`)
- $`S \subset P \subset I`$: Duke and UNC (`strong`), and both with Wake (`top`)
- $`G`$: rules about popular games. Rule $`g`$ needs at least $`f_g`$ games (`fewest`) from the set $`Q_g`$ of games $`(i, j, t)`$ (`of_teams` and `in_round`).
- $`N`$: pairs of a team and a round in which it can't have a bye (`no_bye`)

**Variables**

- $`x_{ijt} \in \{0, 1\}`$: 1 if team $`i`$ plays at home against team $`j`$ in round $`t`$ (`play`). It is fixed to 0 if a given rule doesn't allow the game.

**Model**

Here, $`h_{it} = \sum_{j} x_{ijt}`$ is 1 for a home game, and $`a_{it} = \sum_{j} x_{jit}`$ is 1 for a game away.

```math
\begin{aligned}
& h_{it} + a_{it} \le 1 && \forall i, t \\
& \sum_{t} x_{ijt} = 1 && \forall i \ne j \\
& \sum_{t \in w} a_{it} \le |w| - 1 && \forall i,\ w \in W^A \\
& \sum_{t \in w} h_{it} \le |w| - 1 && \forall i,\ w \in W^H \\
& \sum_{t \in w} h_{it} \ge 1 && \forall i,\ w \in W^{\bar{H}} \\
& \sum_{t \in w} a_{it} \ge 1 && \forall i,\ w \in W^{\bar{A}} \\
& x_{ijt} = x_{jir} && \forall i \ne j,\ (t, r) \in L \\
& a_{i,17} + a_{i,18} \le 1 && \forall i \\
& \sum_{t \in E} h_{it} = 4,\quad \sum_{t \in E} a_{it} = 4 && \forall i \\
& \sum_{t \in E,\ t \le 10} a_{it} \le 3 && \forall i \\
& \sum_{j \in S} (x_{jit} + x_{j,i,t+1}) \le 1 && \forall i \notin S,\ t < 18 \\
& \sum_{j \in P} \sum_{r = t}^{t + 2} (x_{ijr} + x_{jir}) \le 2 && \forall i \notin P,\ t \le 16 \\
& \sum_{(i, j, t) \in Q_g} x_{ijt} \ge f_g && \forall g \in G \\
& h_{it} + a_{it} \ge 1 && \forall (i, t) \in N
\end{aligned}
```

The constraints say, in order:

1. A team has at most one game in a round.
2. Each team plays at home against each other team once.
3. The next four constraints are the rules in the first table.
4. The other constraints are the rules in the second table, in the same order. The given games need two constraints and fixed variables.

The rule for the first five weekends follows from the others. With 4 games away on them, a team would have no game away on the last 4 weekends. The original model has it too.

There is no constraint for the byes. There are 72 games, and nine teams can't have more than four games in a round. So each round has exactly four games and one bye, and each team has two byes.

## Run it

```bash
uv run python miplib/basketball_season/gamspy_model.py           # tight5
uv run python miplib/basketball_season/gamspy_model.py tight2
```

The model fits the demo license.

## Results

CPLEX finds a schedule for each instance.

| Instance | Variables | Constraints | Result | Reference value | Type |
|---|---|---|---|---|---|
| `tight2` (`acc-tight2`) | 1,458 | 1,017 | schedule found | 0 [3] | Published |
| `tight4` (`acc-tight4`) | 1,458 | 1,701 | schedule found | 0 [4] | Published |
| `tight5` (`acc-tight5`) | 1,458 | 1,934 | schedule found | 0 [5] | Published |

The value 0 in MIPLIB only means that there is a schedule.

The source doesn't say which rules belong to which instance. So we wrote the rules with the variables and all constraints of the original model, which is larger than ours, and compared this with the instances. For `acc-tight2` and `acc-tight4`, the numbers of constraints agree (2,520 and 3,285). `acc-tight5` was already made smaller. After simple steps to remove fixed variables, the rules give 1,335 variables, 3,046 constraints and 16,087 nonzeros, the same as the instance after such steps. The page of Walser also has more rules, for example for the quality of the games in February. They are not in these instances.

## Source

- **Problem and data:** the rules are on the [page of J. P. Walser](https://www.ps.uni-saarland.de/~walser/acc/model.html) [2]. It says "All rights reserved" for the model. This is a new model with other variables, and only the rules of the league and the given games are used. There is no `instances.csv`, because there is no file with data to download.

References:

1. G. L. Nemhauser and M. A. Trick, "Scheduling a major college basketball conference", *Operations Research* 46(1) (1998), pp. 1-8.
2. J. P. Walser, "Solving the ACC basketball scheduling problem with integer local search", [web page](https://www.ps.uni-saarland.de/~walser/acc/acc.html), 1998.
3. MIPLIB 2017, instance [`acc-tight2`](https://miplib.zib.de/instance_details_acc-tight2.html).
4. MIPLIB 2017, instance [`acc-tight4`](https://miplib.zib.de/instance_details_acc-tight4.html).
5. MIPLIB 2017, instance [`acc-tight5`](https://miplib.zib.de/instance_details_acc-tight5.html).
