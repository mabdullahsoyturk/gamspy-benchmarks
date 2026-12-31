# Decomposition of a radiation therapy matrix

A tumor gets radiation from a beam. The dose is different for each field of a grid. The beam has a shape: in each row of the grid, the fields that get radiation are next to each other. So several shapes are used one after the other, each for some time, and their doses add up. Choose the shapes and times that give exactly the right doses. The total time comes first, and then the number of shapes.

The instances are from the MiniZinc benchmarks, and MIPLIB has some of them [1, 2].

## Formulation

The model only counts how many shapes with the same time are open at a field. It doesn't have the shapes themselves.

**Sets**

- $`I`$: rows
- $`J`$: columns, from left to right
- $`T = \{1, \dots, \max d_{ij}\}`$: possible times of a shape

**Parameters**

- $`d_{ij}`$: dose of the field (`dose`)

**Variables**

- $`n_t \ge 0`$, integer: number of shapes that are used for the time $`t`$ (`shapes`)
- $`q_{ijt} \ge 0`$, integer: how many of them are open at this field (`open_shapes`)
- $`o_{ijt} \ge 0`$: how many of them have their left end here (`opening`)

**Model**

```math
\begin{aligned}
\min \quad & (|I| |J| + 1) \sum_{t \in T} t \, n_t + \sum_{t \in T} n_t \\
\text{s.t.} \quad & \sum_{t \in T} t \, q_{ijt} = d_{ij} && \forall i, j \\
& o_{ijt} \ge q_{ijt} - q_{i,j-1,t} && \forall i, j, t \\
& \sum_{j \in J} o_{ijt} \le n_t && \forall i, t
\end{aligned}
```

The first part of the objective is the total time. The code has one variable for it and one for the number of shapes. The constraints say, in order:

1. Each field gets the right dose.
2. If more shapes are open than at the field to the left, new ones open here. For the first column, $`q_{i,j-1,t}`$ is 0.
3. In a row, each shape opens at most once.

This is enough to get the shapes: in each row, the code closes the shapes in the order in which they opened.

The shortest total time is known without the model: it is the largest sum of all increases from left to right in a row. The test uses this. The number of shapes is the hard part.

## Run it

```bash
uv run python miplib/radiation_therapy/gamspy_model.py              # i6-7
uv run python miplib/radiation_therapy/gamspy_model.py m18_12_05
```

All instances with up to 7 rows fit the demo license. The code downloads them when they are first used, except for `i6-7` and `01`.

## Results

The last three had a time limit: 100 seconds for `i9-23` and 15 minutes for the two larger ones.

| Instance | Rows and columns | Largest dose | Variables | Constraints | Objective value | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `01` | 5 | 8 | 410 | 267 | 370 | 370 | Proven |
| `i6-7` | 6 | 7 | 513 | 332 | 635 | 635 | Proven |
| `i9-23` | 9 | 23 | 3,751 | 2,153 | 4,358 | 4,356 to 4,358 | Bounded |
| `m18_12_05` | 18 | 12 | 7,790 | 4,430 | 17,569 | 17,566 [1] | Published |
| `m40_10_02` | 40 | 10 | 32,012 | 18,002 | 155,338 | 155,328 [1] | Published |

For the last two, the total time is the shortest one, and only the number of shapes is too large: 19 instead of 16, and 41 instead of 31. The lower bounds are 17,565 and 155,327.

MIPLIB calls the last two `radiationm18-12-05` and `radiationm40-10-02`.

## Source

- **Problem and data:** the problem `radiation` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/radiation) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instances [`radiationm18-12-05`](https://miplib.zib.de/instance_details_radiationm18-12-05.html) and [`radiationm40-10-02`](https://miplib.zib.de/instance_details_radiationm40-10-02.html).
2. MiniZinc benchmarks, problem `radiation`.
