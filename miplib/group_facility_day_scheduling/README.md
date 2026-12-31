# Group, facility and day scheduling

Items must be processed in a facility, each one after the day on which it is produced. A facility processes one group of items on a day, and all items of a group have the same kind. Not every facility can process every item. Choose a facility and a day for each item. The items should be ready before their deadlines, and there should be few groups.

The instances are from the MiniZinc benchmarks, and MIPLIB has some of them [1, 2].

## Formulation

A facility has at most one group on a day. So the facility and the day already say which group an item is in.

**Sets**

- $`I`$: items
- $`K`$: kinds
- $`F`$: facilities
- $`D`$: days
- $`C`$: combinations $`(i, f, d)`$ in which the facility can process the item, and the day is after the item is produced (`can` in the code)
- $`B`$: combinations $`(k, f, d)`$ that at least one item of kind $`k`$ can use (`possible`)

**Parameters**

- $`k_i`$: kind of the item (`kind`)
- $`b_i`$: deadline (`deadline`)
- $`m`$: largest number of items on one day, in all facilities together (`max_items`)

**Variables**

- $`x_{ifd} \in \{0, 1\}`$ for $`(i, f, d) \in C`$: 1 if the item is processed there on this day (`process`)
- $`y_{kfd} \in \{0, 1\}`$ for $`(k, f, d) \in B`$: 1 if the facility has a group of this kind on this day (`group`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{(k,f,d) \in B} y_{kfd} + 100 \sum_{(i,f,d) \in C} \max(0, d - b_i) \, x_{ifd} \\
\text{s.t.} \quad & \sum_{(f,d) : (i,f,d) \in C} x_{ifd} = 1 && \forall i \\
& x_{ifd} \le y_{k_i f d} && \forall (i, f, d) \in C \\
& \sum_{k : (k,f,d) \in B} y_{kfd} \le 1 && \forall f, d \\
& \sum_{(i,f) : (i,f,d) \in C} x_{ifd} \le m && \forall d
\end{aligned}
```

One day of delay costs as much as 100 groups. The constraints say, in order:

1. Each item is processed once.
2. An item needs a group of its kind.
3. A facility has at most one group on a day.
4. There are not too many items on a day.

## Run it

```bash
uv run python miplib/group_facility_day_scheduling/gamspy_model.py                  # n25f5d20m10k3
uv run python miplib/group_facility_day_scheduling/gamspy_model.py n55f2d50m30k3
```

A name has the number of items, facilities and days, the largest number of items on a day, and the largest possible number of kinds. The instance `n25f5d20m10k3` fits the demo license. The code downloads the others when they are first used.

## Results

CPLEX proved all these results.

| Instance | Variables | Constraints | Objective value | Reference value | Type |
|---|---|---|---|---|---|
| `n25f5d20m10k3` | 984 | 902 | 5 | 5 [1] | Published |
| `n55f2d50m30k3` | 2,842 | 2,758 | 6 | 6 [1] | Published |
| `n85f3d50m8k20_10124` | 5,546 | 4,178 | 138 | 138 | Proven |
| `n100f7d50m20k10` | 11,528 | 10,143 | 14 | 14 | Proven |
| `n200f5d50m40k6` | 16,157 | 15,418 | 17 | 17 | Proven |

Only `n85f3d50m8k20_10124` has a delay, and it is one day.

In MIPLIB, `n55f2d50m30k3` has 90,158 variables, because it comes from a model for other solvers that was translated automatically.

## Source

- **Problem and data:** the problem `gfd-schedule2` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/gfd-schedule2) [2], with an [MIT license](DATA_LICENSE). [instances.csv](instances.csv) lists all instances.

References:

1. MIPLIB 2017, instances [`gfd-schedulen25f5d20m10k3i`](https://miplib.zib.de/instance_details_gfd-schedulen25f5d20m10k3i.html) and [`gfd-schedulen55f2d50m30k3i`](https://miplib.zib.de/instance_details_gfd-schedulen55f2d50m30k3i.html).
2. MiniZinc benchmarks, problem `gfd-schedule2`.
