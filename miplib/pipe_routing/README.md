# Pipe routing in a plant

A pipe must connect two machines in a plant. It has straight legs with right angles between them. It can't go through machines, their modules or other pipes. Each bend needs a support, and supports are only possible in some zones. Find the cheapest way for the pipe.

G. Belov submitted this problem to MIPLIB [1]. It has 27 pipes, which are added one by one. When a pipe gets its way, the pipes with smaller numbers are already there. Two short boxes for each pipe with a larger number keep its ends free.

## The rules

- The start and the end of the pipe are given, and also the directions of the first and the last leg.
- A pipe has 3 to 9 legs. Two legs in a row can't be on the same axis.
- All legs have a shortest length, and the first and the last leg also have a longest length.
- The pipe keeps a distance to most obstacles. Its radius is rounded down to a full unit, and one unit is 20 cm.
- The first leg can touch the box where the pipe starts, and the last leg can touch the box where it ends.
- The bottom of each bend is in a zone for supports. The rack for pipes also has five levels where a support is cheap.
- The cost has three parts: the length of the pipe, a cost for each bend, and a cost for each support. The original divides each cost by 100 and adds 1. For example, pipe 3 costs 201 for each unit and 2,001 for each bend. A support costs 1 on a level of the rack, and 51 in the other zones.

## Formulation

**Sets**

- $`N = \{1, \dots, 10\}`$: points of the pipe. The first one is the start, and the last one is the end.
- $`I = \{1, \dots, 9\}`$: legs. Leg $`i`$ goes from point $`i`$ to point $`i + 1`$. If the pipe has fewer legs, the last ones have length 0.
- $`A = \{x, y, z\}`$: axes
- $`S = \{-, +\}`$: signs of a direction. $`(s^1, a^1)`$ is the direction of the first leg (`start`), and $`(s^2, a^2)`$ the one of the last leg (`end`).
- $`O`$: obstacles. $`o^1`$ is the box at the start (`start_box`), and $`o^2`$ the one at the end (`end_box`).
- $`Z`$: zones for supports

**Parameters**

- $`l_a`$ and $`u_a`$: smallest and largest coordinate (`area`)
- $`b_{osa}`$: lower ($`-`$) and upper ($`+`$) corner of the obstacle (`box`)
- $`g_o`$: radius of the pipe plus its distance to the obstacle (`space`)
- $`e_{zsa}`$: limits for a bend in the zone (`zone`)
- $`c_z`$: cost for a support in the zone (`support`)
- $`m`$: shortest length of a leg (`shortest`)
- $`m^1`$ and $`m^2`$: shortest and longest length of the first and the last leg (`shortest_end` and `longest_end`)
- $`p`$ and $`q`$: cost for one unit of pipe, and for a bend (`unit_cost` and `bend_cost`)

**Variables**

- $`x_{na}`$: coordinates of the points. The start and the end are fixed.
- $`y_{isa} \in \{0, 1\}`$: 1 if the leg exists and has this direction (`go`). The direction of the first leg is fixed.
- $`f_{isa} \ge 0`$: length of the leg in this direction (`length`)
- $`w_{iosa} \in \{0, 1\}`$: 1 if the leg is on this side of the obstacle (`beside`)
- $`v_{iz} \in \{0, 1\}`$: 1 if the bend at point $`i`$ has its support in the zone (`inside`)

**Model**

Here, $`Y_i = \sum_{s,a} y_{isa}`$ is 1 if the leg exists, with $`Y_{10} = 0`$. $`E_i = Y_i - Y_{i+1}`$ is 1 for the last leg. $`M`$ is a different large number in each constraint, and the code computes it from the area and the obstacle.

```math
\begin{aligned}
\min \quad & p \sum_{i,s,a} f_{isa} + q \sum_{i > 1} Y_i + \sum_{i > 1, z} c_z v_{iz} \\
\text{s.t.} \quad & x_{i+1,a} = x_{ia} + f_{i+a} - f_{i-a} && \forall i, a \\
& Y_i \le 1,\quad Y_{i+1} \le Y_i && \forall i \\
& Y_i \ge 1 && \forall i \le 3 \\
& \sum_{s} (y_{isa} + y_{i+1,s,a}) \le 1 && \forall i, a \\
& y_{i,s^2,a^2} \ge E_i && \forall i \\
& m\, y_{isa} \le f_{isa} \le (u_a - l_a)\, y_{isa} && \forall i, s, a \\
& m^1 \le f_{1,s^1,a^1} \le m^2 \\
& m^1 E_i \le f_{i,s^2,a^2} \le m^2 + M (1 - E_i) && \forall i \\
& x_{ia} + f_{i+a} + g_o \le b_{o-a} + M (1 - w_{io-a}) && \forall i, o, a \\
& x_{ia} - f_{i-a} - g_o \ge b_{o+a} - M (1 - w_{io+a}) && \forall i, o, a \\
& \sum_{s,a} w_{iosa} \ge Y_i && \forall i,\ o \ne o^2,\ (i, o) \ne (1, o^1) \\
& \sum_{s,a} w_{i,o^2,s,a} \ge Y_{i+1} && \forall i \\
& \sum_{z} v_{iz} = Y_i && \forall i > 1 \\
& \sum_{z} e_{z-a} v_{iz} + l_a (1 - Y_i) \le x_{ia} \le \sum_{z} e_{z+a} v_{iz} + u_a (1 - Y_i) && \forall i > 1,\ a
\end{aligned}
```

The constraints say, in order:

1. A leg connects two points.
2. A leg has one direction at most. After a missing leg, all others are missing too.
3. The first three legs exist.
4. There is a right angle at each bend.
5. The last leg has the given direction.
6. A leg has its shortest length, and no length in the other directions.
7. The next two constraints limit the lengths of the first and the last leg.
8. The next two constraints say what it means to be before or after an obstacle on an axis.
9. Each leg is on one side of each obstacle, except of the box where the pipe starts.
10. The same for the box at the end, but not for the last leg.
11. Each bend has its support in one zone.
12. The bend is inside this zone.

## Run it

```bash
uv run python miplib/pipe_routing/gamspy_model.py       # pipe 3
uv run python miplib/pipe_routing/gamspy_model.py 27
```

The model needs a full license.

## Results

CPLEX proved these results.

| Instance | Obstacles | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `3` (`piperout-03`) | 78 | 4,476 | 5,181 | 74,982 | 74,982 [1] | Published |
| `8` (`piperout-08`) | 100 | 5,664 | 6,567 | 125,055 | 125,055 [2] | Published |
| `20` (`piperout-d20`) | 155 | 8,634 | 10,032 | 29,948 | 29,948 [3] | Published |
| `27` (`piperout-27` and `piperout-d27`) | 181 | 10,038 | 11,670 | 8,124 | 8,124 [4, 5] | Published |

The source also has versions with a rule for the flexibility of the pipe. This model doesn't have that rule.

## Source

- **Problem and data:** the models of G. Belov in the [collection of models](https://miplib.zib.de/downloads/models.zip) of MIPLIB 2017 [1]. It states no license. The two tables in [data](data) only have numbers from these models: the boxes in the plant, and the ends, sizes and costs of the pipes. There is no `instances.csv`, because the tables have all 27 pipes.
- [boxes.csv](data/boxes.csv) has one corner, the size, and the distance that pipes need. The columns `first` and `last` say for which pipes the box is there.

References:

1. MIPLIB 2017, instance [`piperout-03`](https://miplib.zib.de/instance_details_piperout-03.html).
2. MIPLIB 2017, instance [`piperout-08`](https://miplib.zib.de/instance_details_piperout-08.html).
3. MIPLIB 2017, instance [`piperout-d20`](https://miplib.zib.de/instance_details_piperout-d20.html).
4. MIPLIB 2017, instance [`piperout-27`](https://miplib.zib.de/instance_details_piperout-27.html).
5. MIPLIB 2017, instance [`piperout-d27`](https://miplib.zib.de/instance_details_piperout-d27.html).
