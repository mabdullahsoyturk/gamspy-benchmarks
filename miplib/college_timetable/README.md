# Timetable of a small college

A college has courses with several sections, such as four times the same lecture. Each section has a professor, a number of seats and a type of room. Students are in groups, and a group takes all its courses together. Decide when each section takes place, and which section each group joins. Many rules are strict, and some wishes of the professors cost a penalty if they are broken.

J. Friedman submitted this problem to MIPLIB [1].

## The rules

- A week has 5 days with 7 periods. The lunch break is after period 4.
- A lecture has one period on each of its days. A lab has all its periods on one day, without a break between. A lab with 4 periods is always in the morning.
- Some lectures have a given time.
- A professor, a room and a group of students have at most one class at the same time.
- A group joins one section of each course that it needs. The sections have enough seats.
- Some labs belong to a lecture. A group in such a lab must also be in this lecture. It never has the two directly after each other.

These wishes have a penalty:

| Broken wish | Penalty |
|---|---|
| A class on the day off of a professor | 5 for each period |
| The same, but the professor has a second job | 1,005 for each period |
| A professor teaches on all 5 days | 200 |
| A professor teaches in the first and in the last period of a day | 1 |
| A professor with more than 8 periods doesn't teach on Tuesday, and has no second job | 1 |
| A lecture with 3 periods is on three days in a row | 1 |

## Formulation

**Sets**

- $`S`$: sections. $`L \subset S`$ are the lectures, and the other sections are labs.
- $`D`$ and $`T`$: days and periods
- $`P`$, $`G`$ and $`Y`$: professors, groups of students and types of rooms
- $`T_s`$: periods in which a class of the section can start (`can`)
- $`U_{sn}`$: periods $`t`$ for which a class that starts in $`t`$ also takes place in period $`n`$ (`cover`)
- $`S_p`$, $`S_y`$ and $`S_g`$: sections of the professor, sections in this type of room, and sections that the group can join (`teach`, `has_type` and `join`)
- $`S_{gc} \subset S_g`$: the ones for course $`c`$ (`of`)
- $`B`$: pairs of a lecture and a lab that belong together (`tied`)
- $`N`$: pairs of periods without a break between (`neighbor`), in both orders
- $`F`$: sections with a given time, as triples $`(s, d, t)`$ (`fixed`)

**Parameters**

- $`a_s`$: number of classes in a week. It is 1 for a lab (`classes`).
- $`q_s`$: seats (`seats`)
- $`b_g`$: students in the group (`size`)
- $`r_y`$: rooms of this type (`rooms`)

**Variables**

- $`x_{sdt} \in \{0, 1\}`$: 1 if a class of the section starts at this time (`start`)
- $`z_{gs} \in \{0, 1\}`$: 1 if the group is in the section (`assign`)
- $`v_{gsdt} \in \{0, 1\}`$: 1 if the group is in the class that starts at this time (`attend`)
- $`w_{pd} \in \{0, 1\}`$: 1 if the professor works on this day (`works`)
- one variable for each kind of broken wish: `not_free`, `long_day`, `no_break`, `no_tuesday` and `in_row`

**Model**

The objective is the sum of all penalties. The strict rules are:

```math
\begin{aligned}
& \sum_{d} \sum_{t \in T_s} x_{sdt} = a_s && \forall s \\
& \sum_{t} x_{sdt} \le 1 && \forall s \in L,\ d \\
& x_{sdt} = 1 && \forall (s, d, t) \in F \\
& \sum_{s \in S_y} \sum_{t \in U_{sn}} x_{sdt} \le r_y && \forall y, d, n \\
& \sum_{s \in S_p} \sum_{t \in U_{sn}} x_{sdt} \le w_{pd} && \forall p, d, n \\
& \sum_{s \in S_{gc}} z_{gs} = 1 && \forall g, c \\
& \sum_{g} b_g z_{gs} \le q_s && \forall s \\
& z_{gu} \le z_{gs} && \forall g,\ (s, u) \in B \\
& \sum_{d} \sum_{t \in T_s} v_{gsdt} = a_s z_{gs} && \forall g,\ s \in S_g \\
& v_{gsdt} \le x_{sdt} && \forall g,\ s \in S_g,\ d,\ t \in T_s \\
& \sum_{s \in S_g} \sum_{t \in U_{sn}} v_{gsdt} \le 1 && \forall g, d, n \\
& v_{gsdt} + \sum_{k \in U_{un}} v_{gudk} \le 1 && \forall g,\ (s, u) \in B,\ d,\ (t, n) \in N
\end{aligned}
```

The constraints say, in order:

1. Each section has all its classes.
2. A lecture has at most one class on a day.
3. Some classes have a given time. In the code, this is a bound.
4. There are enough rooms of each type.
5. A professor has one class at a time, and only on working days.
6. The group joins one section of each course.
7. The section has enough seats.
8. A group in a lab is also in the lecture of this lab.
9. The next two constraints say that the group attends all classes of its sections.
10. A group has one class at a time.
11. A lecture is not directly before or after its lab.

Five more constraints set the variables for the broken wishes.

The original model decides the room of each class. Here, the rooms of a type are all equal, and each class is one block of periods. If there are never more classes than rooms, each class can keep one room. So it is enough to count them.

## Run it

```bash
uv run python miplib/college_timetable/gamspy_model.py       # the first 4 groups
uv run python miplib/college_timetable/gamspy_model.py 10    # all groups
```

The model always has all sections, and needs a full license.

## Results

CPLEX solved both. All 10 groups take much longer than the first 4.

| Groups | Students | Variables | Constraints | Penalty | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|
| 4 | 43 | 6,127 | 7,430 | 0 | 0 | 0 | Proven |
| 10 (`academictimetablesmall`) | 80 | 12,317 | 15,578 | 0 | 0 | 0 [1] | Published |

A penalty of 0 means that no wish is broken, so it can't be better.

## Source

- **Problem and data:** the model `academicTimeTableSmall` of J. Friedman in the [collection of models](https://miplib.zib.de/downloads/models.zip) of MIPLIB 2017 [1]. It states no license. The numbers are in [data_loader.py](data_loader.py), without the names of the professors. There is no `instances.csv`, because this is the only instance. The model has more rules, for example for sections with several professors. They are not used by the data, so they are not here.

References:

1. MIPLIB 2017, instance [`academictimetablesmall`](https://miplib.zib.de/instance_details_academictimetablesmall.html).
