# Airport capacity allocation

Arrivals and departures share the runways of an airport. More arrivals in a period leave less room for departures. When there are too many flights, which ones should wait, so that the total cost of the delays is as low as possible?

## Formulation

**Sets**

- $`k \in K`$: kinds of flights, arrivals and departures
- $`t \in T`$: periods of 15 minutes (`t` and `p` in the code)
- $`c \in C_t`$: ways to share the capacity of a period (`choices` in the code)

**Parameters**

- $`n_{kp}`$: flights that are planned for period $`p`$ (`flights` in the code)
- $`l_{ktc}`$: most flights of a kind with choice $`c`$ (`limit` in the code)
- $`(t - p)^{1.1}`$: cost of a flight that is planned for $`p`$ and handled in $`t`$ (`delay_cost` in the code)
- $`(|T| + 1 - p)^{1.1}`$: cost of a flight that still waits at the end (`end_cost` in the code)

**Variables**

- $`x_{tc} \in \{0, 1\}`$: 1 if the capacity of period $`t`$ is shared in this way (`choose` in the code)
- $`y_{kpt} \ge 0`$: flights planned for $`p`$ that land or take off in $`t \ge p`$ (`handle` in the code)
- $`w_{kp} \ge 0`$: flights planned for $`p`$ that still wait at the end (`wait` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_k \sum_{p \le t} (t - p)^{1.1}\, y_{kpt} + \sum_{k,p} (|T| + 1 - p)^{1.1}\, w_{kp} \\
\text{s.t.}\quad & \sum_{c \in C_t} x_{tc} = 1 && t \in T \\
& \sum_{t \ge p} y_{kpt} + w_{kp} = n_{kp} && k \in K,\ p \in T \\
& \sum_{p \le t} y_{kpt} \le \sum_{c \in C_t} l_{ktc} x_{tc} && k \in K,\ t \in T
\end{aligned}
```

- **Whole flights:** once the choices are fixed, the rest is a transportation problem. So $`y`$ and $`w`$ don't need to be integer.
- **Order:** each further period of waiting costs a bit more than the one before. So it's always best to handle the flights of one kind in their planned order.

### Capacity

The files describe the capacity of each period in one of two ways:

- **Rectangle:** arrivals and departures each have their own limit. Then there is only one choice.
- **Circle:** the arrivals $`a`$ and departures $`d`$ must fulfill $`a^2 + d^2 \le r^2`$. Only whole flights count, so each number of arrivals has a largest number of departures. The choices are these pairs, without those that are never better than another pair.

This keeps the model linear. A model with the circle itself as a quadratic constraint was much slower.

## Run it

```bash
uv run python or_library/airport_capacity/gamspy_model.py                                 # Chicago, 459 arrivals
uv run python or_library/airport_capacity/gamspy_model.py milan-tab2/Malpensa368/Both/1   # Milan Malpensa, a whole day
```

A name has the archive, the airport with the number of arrivals, the type of the capacities and a running number. The names are the ones of the authors: `Rettangoli` has only rectangles, `Circonf` (or `Circonferenze`) has only circles, and `Both` has both.

The default problem fits the demo license. Only the problems for Malpensa with 273 or 368 arrivals need a full license.

## Data

There are 108 problems for the airports Chicago O'Hare, Milan Malpensa and Rome Fiumicino. They have 8 to 77 periods. Each problem also has a file with a plan of the authors and its cost.

**The cost of a delay:** the description of the data doesn't say what a delay costs. We found the rule with the plans of the authors. If a flight that waits for $`n`$ periods costs $`n^{1.1}`$, then the costs of all 108 plans are equal to the given ones, with all six digits after the decimal point.

## Results

The solver proved the optimal cost of all 108 problems. In 63 of them, it is equal to the cost of the authors. The table shows some examples:

| Problem | Periods | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|
| `chicago-tab3/Chicago459/Both/1` | 25 | 800 | 125 | 1,093.218108 | 1,093.218108 [1] | Published |
| `chicago-tab3/Chicago459/Circonf/1` | 25 | 977 | 125 | 3,678.613726 | 3,678.613726 [1] | Published |
| `chicago-tab3/Chicago565/Both/2` | 31 | 1,274 | 155 | 4,550.117088 | 4,550.117088 [1] | Published |
| `chicago-tab3/Chicago459/Rettangoli/1` | 25 | 725 | 125 | 1,514.395139 | 1,514.395139 [1] | Published |
| `chicago-tab6/Chicago565/Both/4` | 31 | 1,271 | 155 | 1,010.401020 | 1,010.401020 [1] | Published |
| `milan273-tab5/Both/2` | 52 | 3,002 | 260 | 720.162931 | 720.162931 [1] | Published |
| `milan-tab2/Fiumicino/Both/1` | 8 | 112 | 40 | 116.692748 | 116.692748 [1] | Published |
| `milan-tab2/Fiumicino/Both/3` | 8 | 97 | 40 | 76.653998 | 76.653998 | Proven |
| `milan-tab2/Malpensa368/Both/1` | 77 | 6,348 | 385 | 8,133.195823 | 8,133.195823 | Proven |

In the other 45 problems, our cost is lower, by up to 42%. The authors' plans for them leave out some ways to share the capacity. The [description of the data](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/aircap.doc) doesn't mention this, but two rules explain it:

- **Rectangles with a limit of zero:** if one kind of flight isn't possible, their plans don't handle the other kind either.
- **Circles:** they only use some of the pairs. For example, with a radius of 2.832, two arrivals and two departures are possible, because $`2^2 + 2^2 \le 2.832^2`$. In period 7 of `milan-tab2/Fiumicino/Both/3`, their plan has only one departure instead, although more of them wait.

With these two rules added, our model gives the authors' cost in 40 of the 45 problems. We don't use the rules, because they aren't part of the described capacities.

## Source

- [1] **Instances and given plans:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/aircapinfo.html), under the [MIT license](../DATA_LICENSE). P. Dell'Olmo and G. Lulli contributed them.
- **Problem:** P. Dell'Olmo and G. Lulli, ["A dynamic programming approach for the airport capacity allocation problem"](https://doi.org/10.1093/imaman/14.3.235), *IMA Journal of Management Mathematics* 14(3) (2003), 235–249. We only had the abstract, so the formulation here is our own.
