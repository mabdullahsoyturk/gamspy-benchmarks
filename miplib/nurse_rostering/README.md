# Nurse rostering

A hospital needs a number of nurses for each shift of the next four weeks. Each nurse has at most one shift on a day. The contract of a nurse has limits, for example for the days of work in a row, and nurses have wishes for free days. Give the shifts to the nurses, and break as few of these limits and wishes as possible.

This is the problem of the first International Nurse Rostering Competition in 2010 [1]. H. G. Santos and others solved its instances with integer programming, and Santos submitted some of them to MIPLIB [2, 3].

## The points

| Broken rule | Points |
|---|---|
| Too few or too many shifts in the four weeks | 1 for each shift |
| Too few or too many days of work in a row | 1 for each day |
| Too few or too many free days in a row | 1 for each day |
| Work on only one day of a weekend | 1 |
| Different shifts on Saturday and Sunday | 1 for each shift that is only on one of the two days |
| Too many weekends with work in a row | 1 for each weekend |
| A pattern that the nurse doesn't want, such as a late shift and then a day shift | 1 for each time |
| Work on a day or in a shift that the nurse asked not to have | 1 |

- Work and free days at the start and at the end count as they are. The model doesn't know what is before or after the four weeks.
- A night shift before a free weekend is also a pattern in some contracts.
- The competition has more rules. The code stops with an error if an instance needs one that is not here.

## Formulation

For each nurse, the four weeks are a sequence of **stretches**. A stretch is a number of days in a row, with work on all of them or on none. Stretches of work and free stretches take turns. Many rules only depend on one stretch, so its points are known before.

**Sets**

- $`N`$, $`D`$ and $`S`$: nurses, days and shifts
- $`K = \{\text{work}, \text{free}\}`$: kinds of stretches
- $`W`$: weekends. The Saturday is $`d_w`$ and the Sunday is $`d_w + 1`$ (`weekend`).
- $`H_n`$: places in the calendar where an unwanted pattern of the nurse can be (`unwanted`)
- $`A_i`$ and $`F_i`$: days and shifts of the pattern, and its free days (`with_shift` and `without_shift`)

**Parameters**

- $`c_{ds}`$: nurses that the shift needs (`cover`)
- $`p_{nkbe}`$: points for a stretch from day $`b`$ to day $`e`$ (`points`)
- $`q_{nds}`$: requests of the nurse against this shift (`off`)
- $`l_n`$ and $`u_n`$: fewest and most shifts (`fewest` and `most`)
- $`g_n`$: most weekends with work in a row (`limit`)
- $`a_i`$: number of days in the pattern (`length`)

**Variables**

- $`x_{nds} \in \{0, 1\}`$: 1 if the nurse has the shift
- $`y_{nkbe} \in \{0, 1\}`$: 1 for a stretch of this kind from day $`b`$ to day $`e`$ (`stretch`)
- $`f_n, m_n \ge 0`$: missing shifts, and shifts above the limit (`too_few` and `too_many`)
- $`t_{nws} \ge 0`$: 1 if the shift is on only one day of the weekend (`differ`)
- $`v_{nw} \ge 0`$: 1 if the nurse works on the weekend (`busy`)
- $`r_{nw} \ge 0`$: 1 if $`g_n + 1`$ weekends with work start here (`long_row`)
- $`h_{ni} \ge 0`$: 1 if the nurse has the unwanted pattern at place $`i`$ (`hit`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{n,k,b \le e} p_{nkbe} y_{nkbe} + \sum_{n,d,s} q_{nds} x_{nds} + \sum_{n} (f_n + m_n) + \sum_{n,w,s} t_{nws} + \sum_{n,w} r_{nw} + \sum_{n} \sum_{i \in H_n} h_{ni} \\
\text{s.t.} \quad & \sum_{n} x_{nds} = c_{ds} && \forall d, s \\
& \sum_{k,e} y_{nk1e} = 1 && \forall n \\
& \sum_{e \ge d} y_{nkde} = \sum_{k' \ne k} \sum_{b < d} y_{nk'b,d-1} && \forall n, k, d > 1 \\
& \sum_{s} x_{nds} = \sum_{b \le d \le e} y_{n,\text{work},b,e} && \forall n, d \\
& l_n - f_n \le \sum_{d,s} x_{nds} \le u_n + m_n && \forall n \\
& t_{nws} \ge | x_{n,d_w,s} - x_{n,d_w+1,s} | && \forall n, w, s \\
& v_{nw} \ge \sum_{s} x_{nds} && \forall n, w,\ d \in \{d_w, d_w + 1\} \\
& \sum_{w' = w}^{w + g_n} v_{nw'} \le g_n + r_{nw} && \forall n, w \\
& \sum_{(d,s) \in A_i} x_{nds} + \sum_{d \in F_i} \Big( 1 - \sum_{s} x_{nds} \Big) \le a_i - 1 + h_{ni} && \forall n,\ i \in H_n
\end{aligned}
```

The constraints say, in order:

1. Each shift has its nurses.
2. One stretch starts on the first day.
3. After a stretch, one of the other kind starts on the next day.
4. The nurse has one shift on each day of work, and none on free days.
5. The number of shifts should be between its limits.
6. Saturday and Sunday should have the same shift. In the code, these are two constraints.
7. The next two constraints count weekends in a row. Only nurses with such a limit have them.
8. The nurse shouldn't have an unwanted pattern.

The points for work on only one day of a weekend are in $`p_{nkbe}`$, because such a stretch starts on a Sunday or ends on a Saturday.

## Run it

```bash
uv run python miplib/nurse_rostering/gamspy_model.py                 # sprint02
uv run python miplib/nurse_rostering/gamspy_model.py sprint_late03
```

The code downloads the instances when they are first used. They need a full license.

## Results

CPLEX proved these results.

| Instance | Nurses | Variables | Constraints | Points | Reference value | Type |
|---|---|---|---|---|---|---|
| `sprint02` (`nursesched-sprint02`) | 10 | 10,030 | 1,852 | 58 | 58 [3] | Published |
| `sprint_late03` (`nursesched-sprint-late03`) | 10 | 11,440 | 3,287 | 48 | 48 [4] | Published |
| `medium04` (`nursesched-medium04`) | 31 | 29,326 | 3,739 | 237 | 237 [5] | Published |

## Source

- **Problem:** the rules of the competition [1].
- **Data:** the instances of the competition. The files are in the examples of [OptaPlanner](https://github.com/kiegroup/optaplanner/tree/8.38.0.Final/optaplanner-examples/data/nurserostering/import), which has an Apache 2.0 license. We didn't find a license for the data itself, so it is not in this repo. [instances.csv](instances.csv) has the links.

References:

1. S. Haspeslagh, P. De Causmaecker, M. Stølevik and A. Schaerf, "First international nurse rostering competition 2010", [description](https://patat.cs.kuleuven.be/sites/patat.cs.kuleuven.be/files/inrc1/nrpcompetition_description.pdf), 2010.
2. H. G. Santos, T. A. M. Toffolo, R. A. M. Gomes and S. Ribas, "Integer programming techniques for the nurse rostering problem", *Annals of Operations Research* 239 (2016), pp. 225-251.
3. MIPLIB 2017, instance [`nursesched-sprint02`](https://miplib.zib.de/instance_details_nursesched-sprint02.html).
4. MIPLIB 2017, instance [`nursesched-sprint-late03`](https://miplib.zib.de/instance_details_nursesched-sprint-late03.html).
5. MIPLIB 2017, instance [`nursesched-medium04`](https://miplib.zib.de/instance_details_nursesched-medium04.html).
