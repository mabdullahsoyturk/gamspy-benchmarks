# High school timetabling

In a high school, each class has some courses, and each course has one teacher. Make the timetable for a week. A teacher and a class can only have one lesson at a time. Some wishes should be met too: teachers want to come on few days and without idle periods, and some courses want double lessons.

The archive of the High School Timetabling Project has seven instances from Brazil [1, 2]. Five are from one public school, and two are artificial. G. Fonseca submitted one of them to MIPLIB [3].

## The rules

- A week has 5 days with 5 periods.
- A course has at most one lesson on a day. A lesson has one or two periods.
- Some teachers aren't there on some days.

| Broken wish | Penalty |
|---|---|
| A teacher has a free period between two lessons on the same day | 3 for each period |
| A teacher comes on more days than wanted | 9 for each day |
| A course has fewer double lessons than wanted | 1 for each lesson |

The archive has many more kinds of rules for other schools. Two of the instances from Brazil, 5 and 7, also have a penalty if a teacher comes on too few days. The code stops with an error if a file has one of these rules.

## Formulation

**Sets**

- $`C`$: courses
- $`D`$ and $`P`$: days and periods
- $`R`$: teachers and classes. $`K \subset R`$ are the teachers (`k`).
- $`C_r`$: courses of the teacher or class (`joins`)
- $`U`$: triples $`(r, d, p)`$ at which the teacher or class can't have lessons (`never`)

**Parameters**

- $`l_c`$: periods in a week (`periods`)
- $`w_c`$: wanted double lessons (`doubles`)
- $`u_r`$: wanted limit for the days of the teacher (`most_days`)

**Variables**

- $`x_{cdp} \in \{0, 1\}`$: 1 for a lesson with one period (`single`)
- $`y_{cdp} \in \{0, 1\}`$: 1 for a lesson in periods $`p`$ and $`p + 1`$ (`double`). It can't start in the last period.
- $`s_{rdbe} \in \{0, 1\}`$: 1 if the teacher is in the school from period $`b`$ to period $`e`$ (`stay`)
- $`m_c \ge 0`$: missing double lessons (`missing`)
- $`t_r \ge 0`$: days above the limit (`extra_days`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{c} m_c + 3 \Big( \sum_{r \in K} \sum_{d,\, b \le e} (e - b + 1) s_{rdbe} - \sum_{c} l_c \Big) + 9 \sum_{r \in K} t_r \\
\text{s.t.} \quad & \sum_{d,p} (x_{cdp} + 2 y_{cdp}) = l_c && \forall c \\
& \sum_{p} (x_{cdp} + y_{cdp}) \le 1 && \forall c, d \\
& \sum_{c \in C_r} (x_{cdp} + y_{cdp} + y_{cd,p-1}) \le \sum_{b \le p \le e} s_{rdbe} && \forall r \in K,\ d, p \\
& \sum_{c \in C_r} (x_{cdp} + y_{cdp} + y_{cd,p-1}) \le 1 && \forall r \in R \setminus K,\ d, p \\
& \sum_{b \le e} s_{rdbe} \le 1 && \forall r \in K,\ d \\
& \sum_{d,p} y_{cdp} + m_c \ge w_c && \forall c \\
& \sum_{d,\, b \le e} s_{rdbe} \le u_r + t_r && \forall r \in K
\end{aligned}
```

The constraints say, in order:

1. Each course has all its periods.
2. A course has at most one lesson on a day.
3. A teacher has at most one lesson at a time, and only while in the school.
4. A class has at most one lesson at a time.
5. A teacher comes at most once a day.
6. A course should have its double lessons.
7. A teacher should come on few days.

For the triples in $`U`$, the right side of constraints 3 and 4 is 0. In the code, the two are one equation.

The idle periods of a teacher are the time in the school without the lessons. All lessons have to take place, so only the time in the school matters. This gives very good lower bounds.

## Run it

```bash
uv run python miplib/school_timetabling/gamspy_model.py                   # BrazilInstance1
uv run python miplib/school_timetabling/gamspy_model.py BrazilInstance3
```

The code downloads the instances when they are first used. The first one fits the demo license. The others need a full license.

## Results

CPLEX proved these results.

| Instance | Teachers | Classes | Courses | Variables | Constraints | Penalty | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|---|---|
| `BrazilInstance1` | 8 | 3 | 21 | 1,679 | 470 | 41 | 41 | 41 [2] | Published |
| `BrazilInstance2` | 14 | 6 | 63 | 4,277 | 1,025 | 5 | 5 | 5 [2] | Published |
| `BrazilInstance3` (`brazil3`) | 16 | 8 | 69 | 4,735 | 1,179 | 24 | 24 | 24 [3] | Published |

The files also have solutions. For these three instances, a test calculates the penalty of the best solution with our rules, and gets the published value.

## Source

- **Problem and data:** the [archive](https://www.utwente.nl/en/eemcs/dmmp/hstt/datasets/Brazil/) of the High School Timetabling Project [1, 2]. It states no license, so the data is not in this repo. [instances.csv](instances.csv) has the links to the five instances that the model can solve.

References:

1. G. Post, S. Ahmadi, S. Daskalaki, J. H. Kingston, J. Kyngas, C. Nurmi and D. Ranson, "An XML format for benchmarks in high school timetabling", *Annals of Operations Research* 194 (2012), pp. 385-397.
2. High School Timetabling Project, [pages of the Brazilian instances](https://www.utwente.nl/en/eemcs/dmmp/hstt/datasets/Brazil/).
3. MIPLIB 2017, instance [`brazil3`](https://miplib.zib.de/instance_details_brazil3.html).
