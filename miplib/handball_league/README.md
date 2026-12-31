# Schedule of a handball league

A league has 14 teams in two divisions, and 33 rounds. In rounds 1 to 7, each team plays against the others in its division, and has one round without a game. In rounds 8 to 20, it plays against all other teams. Rounds 21 to 33 have these 13 rounds again in reverse, at the arena of the other team. Sometimes the arena of a team is busy. Choose who plays whom, where and when, with as few games as possible in busy arenas.

J. Larson, M. Johansson and M. Carlsson solved this problem for the Swedish league Elitserien [1]. The instances are from the MiniZinc benchmarks, and MIPLIB has some of them [2, 3].

## The rules

- If two teams play twice or more, they change the venue each time.
- A team plays at home and away in turns, also around its round without a game. The only exception is a **break**. After a break in round 9, the games in rounds 9 and 10 are both at home, or both away. A break is in round 9, 11, 13, 15, 17 or 19, and a team has at most one.
- Two teams of the same division share each break. They are never both at home, never both away and never both without a game.
- In each division, three pairs of teams have a break and one team has none.
- Some given pairs of teams must share a break, so they are never at home in the same round.
- Some rounds have a derby. With three rivals, at least two of them play against each other. With four rivals, all of them do.

## Places in the schedule

The rules leave few possibilities for home and away games. So we don't decide for each team and round. Instead, the schedule has 14 **places**, and each team gets one:

- Places 1 to 7 are for one division. The team of place 1 has no game in round 1, the one of place 2 has none in round 2, and so on. The teams of places 1, 3, 5 and 7 start at home, and the others away. (Place 1 starts in round 2.)
- Places 8 to 14 are the same for the other division, but with home and away exchanged.

Three facts explain this:

- **The rounds without a game are different.** In each of the rounds 1 to 7, a division has seven teams, so one of them has no game.
- **Teams with the same break have neighboring places.** Between their two rounds without a game, both teams would be at the same venue. So there can't be a round between these two.
- **The divisions are opposite.** One team without a break in each division has an odd place. If both had the same venues after round 7, they could never play against each other.

In a division, the original model also has a rule for the first game of each team: an odd place starts at home if place 2 starts away, and the other way around.

## Formulation

**Sets**

- $`T`$: teams. $`T_1`$ are the teams of the first division (`first`).
- $`R = \{1, \dots, 14\}`$: places. Two places are in the same division if both are at most 7, or none is (`same`).
- $`P = \{1, \dots, 20\}`$: rounds. $`P^{early}`$ are the first seven (`early`).
- $`B = \{0, 9, 11, 13, 15, 17, 19\}`$: breaks, where 0 means no break
- $`G`$: possible games $`(r, s, p)`$. In early rounds, both places are in the same division (`game`).
- $`H_{rp}`$ and $`A_{rp}`$: breaks with which place $`r`$ is at home or away in round $`p`$ (`at`)
- $`E`$: pairs of teams that must share a break (`partner`)
- $`D`$: derbies, with the rivals $`T_d`$ and the round $`p_d`$ (`rival` and `derby_round`). A derby in the rounds 21 to 33 moves to the round with the same games.

**Parameters**

- $`c_{trb}`$: home games of team $`t`$ in its busy arena in all 33 rounds, if it has place $`r`$ and break $`b`$ (`clashes`)

**Variables**

- $`x_{rsp} \in \{0, 1\}`$ for $`(r, s, p) \in G`$: 1 if the team of place $`r`$ is at home against the one of place $`s`$ (`play`)
- $`y_{trb} \in \{0, 1\}`$: 1 if team $`t`$ has place $`r`$ and break $`b`$ (`choose`)
- $`n_{rb} \in \{0, 1\}`$: 1 if places $`r`$ and $`r + 1`$ have break $`b`$ (`neighbors`). It is 0 for $`r = 7`$ and $`r = 14`$.
- $`m_{erb} \in \{0, 1\}`$: 1 if the teams of pair $`e`$ have places $`r`$ and $`r + 1`$ and break $`b`$ (`near`). It is 0 for $`r = 7`$, $`r = 14`$ and $`b = 0`$.
- $`l \in \{0, 1\}`$: 1 if the first division has places 1 to 7 (`low_first`)
- $`z_{drs} \in \{0, 1\}`$: 1 if two rivals of derby $`d`$ have places $`r`$ and $`s`$ and play against each other (`met`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{t,r,b} c_{trb} y_{trb} \\
\text{s.t.} \quad & \sum_{r,b} y_{trb} = 1 && \forall t \\
& \sum_{t,b} y_{trb} = 1 && \forall r \\
& \sum_{r \le 7} \sum_{b} y_{trb} = l && \forall t \in T_1 \\
& \sum_{s} x_{rsp} = \sum_{t} \sum_{b \in H_{rp}} y_{trb} && \forall r, p \\
& \sum_{s} x_{srp} = \sum_{t} \sum_{b \in A_{rp}} y_{trb} && \forall r, p \\
& \sum_{p \in P^{early}} (x_{rsp} + x_{srp}) = 1 && \forall r < s \text{ in the same division} \\
& \sum_{p} x_{rsp} = 1 && \forall r \ne s \text{ in the same division} \\
& \sum_{p \notin P^{early}} (x_{rsp} + x_{srp}) = 1 && \forall r \le 7 < s \\
& \sum_{t} y_{trb} = n_{rb} + n_{r-1,b} && \forall r,\ b \ne 0 \\
& \sum_{r} n_{rb} = 1 && \forall b \ne 0 \\
& \sum_{t} \sum_{r \le 7} y_{tr0} = 1 \\
& \sum_{t \in e} y_{trb} = m_{erb} + m_{e,r-1,b} && \forall e, r, b \\
& \sum_{s} (z_{drs} + z_{dsr}) \le \sum_{t \in T_d} \sum_{b} y_{trb} && \forall d, r \\
& z_{drs} \le x_{rs,p_d} && \forall d, r, s \\
& \sum_{r,s} z_{drs} \ge \lfloor |T_d| / 2 \rfloor && \forall d
\end{aligned}
```

The constraints say, in order:

1. Each team has one place and one break.
2. Each place has one team.
3. The teams of the first division all have places 1 to 7, or none of them has.
4. A place has a home game in the rounds in which its break says so.
5. The same for away games.
6. Two teams of a division play once in the early rounds.
7. Each of them is at home once in rounds 1 to 20. So they also play once in the later rounds, at the other venue.
8. Two teams of different divisions play once in the later rounds.
9. Two neighboring places have the same break.
10. Each break is used by one pair of places.
11. One team in places 1 to 7 has no break. Then this is also true for places 8 to 14.
12. The teams of a given pair are such neighbors.
13. A derby counts a game of a place only if a rival has this place, and at most once.
14. The game is in the round of the derby.
15. There are enough of these games: one for three rivals, and two for four.

## Run it

```bash
uv run python miplib/handball_league/gamspy_model.py             # handball14
uv run python miplib/handball_league/gamspy_model.py handball3
```

All instances have the same size, and they need a full license. The code downloads them when they are first used, except for `handball14`.

## Results

CPLEX proved these results. The model has 5,195 variables and 1,690 constraints.

| Instance | Home games in a busy arena | Reference value | Type |
|---|---|---|---|
| `handball14` (`elitserienhandball14i`) | 2 | 2 [2] | Published |
| `handball3` (`elitserienhandball3i`) | 4 | 4 [2] | Published |

The instances in MIPLIB have more than 32,000 variables, because they come from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `elitserien` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/elitserien) [3], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. J. Larson, M. Johansson and M. Carlsson, "An integrated constraint programming approach to scheduling sports leagues with divisional and round-robin tournaments", CPAIOR 2014, pp. 144-158.
2. MIPLIB 2017, instances [`elitserienhandball14i`](https://miplib.zib.de/instance_details_elitserienhandball14i.html) and [`elitserienhandball3i`](https://miplib.zib.de/instance_details_elitserienhandball3i.html).
3. J. Larson and M. Carlsson, model `elitserien`, MiniZinc Challenge 2014.
