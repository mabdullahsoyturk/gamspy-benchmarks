# Curriculum-based course timetabling

A university has courses with several lectures in a week. Some courses form a curriculum, and the students of a curriculum attend all of them. Give a period to each lecture, so that no students and no teachers have two lectures at the same time. Some wishes should be met too, and each broken wish costs a penalty.

This was a part of the International Timetabling Competition 2007 [1]. In the competition, the lectures also get rooms. G. Lach and M. E. Lübbecke first choose only the periods, but in such a way that good rooms remain [2]. M. Sørensen submitted this first step to MIPLIB, and we solve the same step here [3].

## Formulation

**Sets**

- $`C`$: courses
- $`D`$ and $`P`$: days and periods of the week. $`P_d`$ has the periods of day $`d`$ (`of_day`).
- $`P_c`$: periods that the course can have (`can`)
- $`K`$: teachers. $`C_k`$ has the courses of teacher $`k`$ (`teach`).
- $`Q`$: curricula. $`C_q`$ has the courses of curriculum $`q`$ (`of`).
- $`N_p`$: periods directly before or after $`p`$ on the same day (`next_to`)
- $`S`$: numbers of students at which something changes, because a room or a course has this size (`s`)

**Parameters**

- $`l_c`$: lectures in a week (`lectures`)
- $`w_c`$: wanted number of days with a lecture (`fewest_days`)
- $`R`$: number of rooms
- $`r_s`$: number of rooms for more than $`s`$ students (`rooms`)
- $`a_s`$: difference between $`s`$ and the next larger number in $`S`$ (`step`)

**Variables**

- $`x_{cp} \in \{0, 1\}`$: 1 if the course has a lecture in the period
- $`u_{cd} \in \{0, 1\}`$: 1 if the course has a lecture on the day (`use`)
- $`m_c \ge 0`$: missing days (`missing_days`)
- $`i_{qp} \ge 0`$: 1 if the curriculum has a lecture without another one directly before or after (`alone`)
- $`o_{sp} \ge 0`$: courses with more than $`s`$ students that get a room for $`s`$ students or fewer (`too_large`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{s,p} a_s o_{sp} + 5 \sum_{c} m_c + 2 \sum_{q,p} i_{qp} \\
\text{s.t.} \quad & \sum_{p \in P_c} x_{cp} = l_c && \forall c \\
& \sum_{c \in C_k} x_{cp} \le 1 && \forall k, p \\
& \sum_{c \in C_q} x_{cp} \le 1 && \forall q, p \\
& \sum_{c} x_{cp} \le R && \forall p \\
& \sum_{c \text{ with more than } s \text{ students}} x_{cp} \le r_s + o_{sp} && \forall s, p \\
& u_{cd} \le \sum_{p \in P_d} x_{cp} && \forall c, d \\
& \sum_{d} u_{cd} + m_c \ge w_c && \forall c \\
& i_{qp} \ge \sum_{c \in C_q} \Big( x_{cp} - \sum_{r \in N_p} x_{cr} \Big) && \forall q, p
\end{aligned}
```

The constraints say, in order:

1. Each course has all its lectures.
2. A teacher has one lecture at a time.
3. The students of a curriculum have one lecture at a time.
4. There is a room for each lecture.
5. Large courses need large rooms. Each student without a seat costs 1.
6. The next two constraints count the days of a course. Each missing day costs 5.
7. A lecture of a curriculum should be next to another one. If it isn't, it costs 2.

Constraint 5 is exact without choosing rooms. In each period, it is best to give the largest room to the largest course, and so on. Then the number of courses above each size is all that matters. The code leaves out the sizes for which there are always enough rooms.

## Run it

```bash
uv run python miplib/curriculum_timetabling/gamspy_model.py          # comp01
uv run python miplib/curriculum_timetabling/gamspy_model.py comp07
```

The code downloads the instances when they are first used. All of them need a full license.

## Results

CPLEX proved these results.

| Instance | Courses | Lectures | Curricula | Variables | Constraints | Penalty | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `comp01` | 30 | 160 | 14 | 1,915 | 2,236 | 4 | 4 | Proven |
| `comp07` (`comp07-2idx`) | 131 | 434 | 77 | 6,732 | 8,171 | 6 | 6 [3] | Published |
| `comp08` (`comp08-2idx`) | 86 | 324 | 61 | 4,757 | 6,108 | 37 | 37 [4] | Published |
| `comp11` | 30 | 162 | 13 | 2,516 | 2,967 | 0 | 0 | Proven |

The competition also counts how many rooms a course has. So its results can be higher.

## Source

- **Problem:** the report about the competition [1] and the first step in the paper [2].
- **Data:** the instances of the competition, from the University of Udine. The files are in the examples of [OptaPlanner](https://github.com/kiegroup/optaplanner/tree/8.38.0.Final/optaplanner-examples/data/curriculumcourse/import), which has an Apache 2.0 license. We didn't find a license for the data itself, so it is not in this repo. [instances.csv](instances.csv) has the links to the instances 1 to 14. MIPLIB also has `comp21-2idx`, which OptaPlanner doesn't have.

References:

1. L. Di Gaspero, B. McCollum and A. Schaerf, "The second international timetabling competition (ITC-2007): curriculum-based course timetabling (track 3)", technical report, 2007.
2. G. Lach and M. E. Lübbecke, "Curriculum based course timetabling: new solutions to Udine benchmark instances", *Annals of Operations Research* 194(1) (2012), pp. 255-272.
3. MIPLIB 2017, instance [`comp07-2idx`](https://miplib.zib.de/instance_details_comp07-2idx.html).
4. MIPLIB 2017, instance [`comp08-2idx`](https://miplib.zib.de/instance_details_comp08-2idx.html).
