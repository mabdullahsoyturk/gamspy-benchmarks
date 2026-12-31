# Train rescheduling after a delay

Trains go from the first station to the last one on a single track. At the stations in the middle, people arrive all the time, and they all want to go to the last station. Then one train has a delay. Choose new times for the trains, so that the sum of the arrival times of all people is as small as possible.

A train can wait longer at a station to take more people, or it can stop there without taking anyone. But it can't overtake another train.

This problem is from the MiniZinc Challenge, and MIPLIB has two instances [1, 2].

## Formulation

All times are whole minutes.

**Sets**

- $`I`$: trains in their order, from 1 to $`n`$
- $`J`$: stations in their order, from 1 to $`m`$. The set $`J'`$ has the stations between the first and the last one (`middle`).
- $`B`$: binary digits of a time, from 0 to $`\lfloor \log_2 L \rfloor`$

**Parameters**

- $`p_{ij}`$: planned departure (`planned`)
- $`t_j`$: minutes to the next station (`travel`)
- $`a_j`$: time at which the first people arrive at the station (`first`)
- $`e_j = p_{nj}`$: time after which no more people arrive (`final`)
- $`w_j`$: people who arrive in a minute (`passengers`)
- $`u_i = p_{i,m-1} + t_{m-1}`$: earliest arrival at the last station (`soonest`)
- $`Q`$: capacity of a train (`capacity`)
- $`L`$: end of the day (`latest`)
- $`i^*`$, $`s`$, $`h`$: the delayed train, the time at which its delay starts, and the length of the delay (`delayed`, `delay_start`, `delay`)
- $`j^*`$: first station from which this train has a planned departure after $`s`$ (`late_stop`)

**Variables**

- $`A_{ij}, D_{ij} \in \{0, \dots, L\}`$: arrival and departure of the train. $`A_{i1}`$ is 0. $`D_{ij}`$ is at least $`p_{ij}`$ for $`j < m`$, and equal to it if $`p_{ij} \le s`$ (`arrive`, `depart`).
- $`c_{ij} \in \{a_j, \dots, e_j\}`$ for $`j \in J'`$: the trains up to $`i`$ take all people who came until this time. For the last train, it is $`e_j`$ (`cutoff`).
- $`b_{ij} \ge 0`$: people who get on (`board`)
- $`q_{ij} \in [0, Q]`$: people in the train after the station (`on_train`)
- $`y^1_{ij}, y^2_{ij}, y^3_{ij} \in \{0, 1\}`$: reasons why nobody else gets on. Everybody who came until the departure is on the train, nobody comes later, or the train is full (`leaves_with_all`, `was_last`, `is_full`).
- $`z_{ij} \in \{0, 1\}`$: 1 only if there is space for at least 100 people when the train arrives (`much_space`)
- $`x_{ik} \in \{0, 1\}`$ for $`k \in B`$: binary digits of the minutes between $`u_i`$ and the arrival at the last station (`digit`)
- $`g_{ik} \ge 0`$ for $`k \in B`$: people in the train if the digit is 1, and 0 otherwise (`counted`)

**Model**

To shorten the constraints, $`c_{0j}`$ is $`a_j`$, $`q_{i0}`$ is 0, and $`b_{ij}`$ is 0 at the first and the last station.

```math
\begin{aligned}
\min \quad & \sum_{i} u_i q_{im} + \sum_{i} \sum_{k \in B} 2^k g_{ik} \\
\text{s.t.} \quad & A_{i,j+1} \ge D_{ij} + t_j && \forall i,\ j < m \\
& D_{ij} \ge A_{ij}, \quad D_{im} = A_{im} && \forall i, j \\
& D_{i^* j^*} \ge s + h \\
& A_{i^* j^*} \ge D_{i^*, j^*-1} + t_{j^*-1} + h && \text{if } j^* > 1 \text{ and } s < p_{i^*, j^*-1} + t_{j^*-1} \\
& D_{i1} \ge D_{i-1,1} + 1 && \forall i > 1 \\
& A_{ij} \ge D_{i-1,j} + 2 && \forall i > 1,\ j \in J' \\
& c_{i-1,j} \le c_{ij} \le D_{ij} && \forall i,\ j \in J' \\
& b_{ij} = w_j (c_{ij} - c_{i-1,j}) && \forall i,\ j \in J' \\
& q_{ij} = q_{i,j-1} + b_{ij} && \forall i, j \\
& c_{ij} - c_{i-1,j} \le (e_j - a_j)(y^1_{ij} + y^2_{ij} + y^3_{ij}) && \forall i,\ j \in J' \\
& c_{ij} \ge D_{ij} - L (1 - y^1_{ij}) && \forall i,\ j \in J' \\
& c_{ij} \ge a_j + (e_j - a_j) y^2_{ij} && \forall i,\ j \in J' \\
& q_{ij} + w_j \ge (Q + 1) y^3_{ij} && \forall i,\ j \in J' \\
& Q - q_{i,j-1} \ge 100 z_{ij} && \forall i,\ j \in J' \\
& b_{ij} \le 20 (D_{ij} - A_{ij}) + Q z_{ij} && \forall i,\ j \in J' \\
& b_{ij} \le 50 (D_{ij} - A_{ij}) && \forall i,\ j \in J' \\
& A_{im} = u_i + \sum_{k \in B} 2^k x_{ik} && \forall i \\
& g_{ik} \ge q_{im} - Q (1 - x_{ik}) && \forall i,\ k \in B
\end{aligned}
```

The constraints say, in order:

1. A train needs some time to the next station.
2. It departs after it arrives. At the last station, both times are the same.
3. The delayed train can't depart before the delay is over.
4. If this train is between two stations when the delay starts, it arrives later.
5. The trains leave the first station in their order.
6. At the other stations, a train arrives at least two minutes after the one before it has left.
7. The people get on in the order in which they came, and before the departure.
8. The number of people who get on depends on the time in which they came.
9. The people stay on the train until the last station.
10. If anyone gets on, one of the three reasons is true. So a train that takes anyone doesn't leave people behind if it has space for them.
11. The next three constraints say what the reasons mean. A train is full if the people of one more minute don't fit.
12. If there is space for at least 100 people, 50 people can get on in a minute. Otherwise, only 20 can. Three constraints say this.
13. The last two constraints are for the objective.

**Objective**

The sum of the arrival times is $`\sum_i q_{im} A_{im}`$, the product of two variables. To keep the model linear, the minutes after the earliest arrival $`u_i`$ are written with binary digits. Each digit $`k`$ that is 1 adds $`2^k`$ minutes for each person in the train.

CPLEX can also solve the model with the product, but it isn't convex then. In two of our random tests, CPLEX called a solution optimal that wasn't.

## Run it

```bash
uv run python miplib/train_rescheduling/gamspy_model.py               # instance.6
uv run python miplib/train_rescheduling/gamspy_model.py instance.2
```

All instances fit the demo license. The code downloads them when they are first used, except for `instance.1` and `instance.6`.

## Results

CPLEX proved all these results.

| Instance | Trains | Stations | Start of the delay | Length of the delay | Variables | Constraints | Sum of the arrival times | Reference value | Type |
|---|---|---|---|---|---|---|---|---|---|
| `instance.1` | 3 | 3 | 5 | 5 | 111 | 98 | 6,630 | 6,630 | Proven |
| `instance.6` (`traininstance6`) | 4 | 4 | 15 | 5 | 184 | 186 | 28,290 | 28,290 [1] | Published |
| `instance.17` | 4 | 4 | 15 | 5 | 184 | 186 | 37,780 | 37,780 | Proven |
| `instance.2` (`traininstance2`) | 5 | 5 | 5 | 5 | 275 | 302 | 71,820 | 71,820 [1] | Published |
| `instance.3` | 5 | 5 | 5 | 10 | 275 | 302 | 72,330 | 72,330 | Proven |
| `instance.10` | 5 | 5 | 15 | 20 | 275 | 302 | 77,110 | 77,110 | Proven |
| `instance.16` | 5 | 5 | 29 | 17 | 275 | 303 | 93,925 | 93,925 | Proven |

MIPLIB has two of these instances. They have 10,218 and 12,890 variables in MIPLIB, because they come from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `train` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/train) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instances [`traininstance6`](https://miplib.zib.de/instance_details_traininstance6.html) and [`traininstance2`](https://miplib.zib.de/instance_details_traininstance2.html).
2. MiniZinc benchmarks, problem `train`.
