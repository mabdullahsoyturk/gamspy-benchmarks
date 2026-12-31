# Timetabling

A school week has a number of periods. Each class needs a given number of lessons with each teacher in each room. Schedule all lessons so that no class, teacher or room has two at the same time.

These instances are called "hard timetabling", because they leave no slack: every class, teacher and room is busy in every period.

## Formulation

**Sets**

- $`c \in C`$: classes
- $`t \in T`$: teachers
- $`r \in R`$: rooms
- $`p \in P`$: periods

**Parameters**

- $`n_{ctr}`$: number of lessons that class $`c`$ needs with teacher $`t`$ in room $`r`$ (`lessons` in the code)

**Variables**

- $`x_{ctrp} \in \{0, 1\}`$: 1 if class $`c`$ meets teacher $`t`$ in room $`r`$ in period $`p`$ (`meet` in the code)

**Constraints**

```math
\begin{aligned}
& \sum_{p \in P} x_{ctrp} = n_{ctr} && \forall c \in C,\ t \in T,\ r \in R \\
& \sum_{t \in T} \sum_{r \in R} x_{ctrp} \le 1 && \forall c \in C,\ p \in P \\
& \sum_{c \in C} \sum_{r \in R} x_{ctrp} \le 1 && \forall t \in T,\ p \in P \\
& \sum_{c \in C} \sum_{t \in T} x_{ctrp} \le 1 && \forall r \in R,\ p \in P
\end{aligned}
```

The first constraint schedules all lessons. The others make sure that a class, a teacher and a room each have at most one lesson per period.

There is no objective, because any timetable without clashes is as good as any other. In GAMSPy, that is `sense="feasibility"`.

## Run it

```bash
uv run python or_library/timetabling/gamspy_model.py          # hdtt4
uv run python or_library/timetabling/gamspy_model.py hdtt8    # needs a full license
```

The first one fits the demo license. [instances.csv](instances.csv) lists all five instances. The number in the name is the number of classes, teachers and rooms.

OR-Library also has the files `hdtt4list.txt` and `hdtt4note.txt`, and the same for the other instances. They contain the same lessons in words and the size of the instance, so they aren't needed here.

## Results

OR-Library states that the best timetable for each instance has zero clashes. CPLEX, GAMSPy's default solver for this model, found one for all of them. The tests count the clashes in the timetable.

| Instance | Classes, teachers and rooms | Periods | Lessons | Variables | Constraints | Clashes | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `hdtt4` | 4 | 30 | 120 | 1,920 | 424 | 0 | 0 [1] | Published |
| `hdtt5` | 5 | 30 | 150 | 3,750 | 575 | 0 | 0 [1] | Published |
| `hdtt6` | 6 | 30 | 180 | 6,480 | 756 | 0 | 0 [1] | Published |
| `hdtt7` | 7 | 30 | 210 | 10,290 | 973 | 0 | 0 [1] | Published |
| `hdtt8` | 8 | 30 | 240 | 15,360 | 1,232 | 0 | 0 [1] | Published |

## Source

- **Instances:** [OR-Library, timetabling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/tableinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by Kate Smith-Miles.
- **Origin:** D. Abramson and H. Dang, "School timetables: a case study in simulated annealing: sequential and parallel algorithms", in V. Vidal (ed.), *Lecture Notes in Economics and Mathematics Systems*, chapter 5, Springer (1993), 103–124, as cited by OR-Library.

References:

1. OR-Library, [timetabling](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/tableinfo.html): "The optimal objective function for each of these problems is zero clashes."
