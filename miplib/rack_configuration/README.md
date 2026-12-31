# Rack configuration

An electronic system has **elements**, such as controllers. Each element needs some **modules**, which sit in **frames**, and the frames are in **racks**. Find a system that follows all technical rules, with as few objects as possible.

G. Schenner and R. Taupe wrote this problem for the MiniZinc Challenge 2016, and MIPLIB has some instances [1, 2]. There, every solution is good. We look for the smallest one instead, because then the result can be checked.

## The rules

| Element | Modules |
|---|---|
| `ElementA` | 1 of type `ModuleI` |
| `ElementB` | 2 of type `ModuleII` |
| `ElementC` | 3 of type `ModuleIII` |
| `ElementD` | 4 of type `ModuleIV` |

- All modules of an element are in the same frame. There are no other modules of these four types.
- Modules of the type `ModuleV` belong to no element. A frame with a `ModuleII` must also have a `ModuleV`.
- A frame has space for 6 modules.
- A `RackSingle` has exactly 4 frames, and a `RackDouble` has exactly 8. All frames are in racks.
- The system is one more object, the `Configuration`.
- An instance has a smallest and a largest number for the objects of each class, and a limit for all objects together. For example, `030_e6_cc` has exactly 6 elements and at most 30 objects.

## Formulation

**Sets**

- $`C`$: classes of objects
- $`C^{main} \subset C`$: the five classes that aren't a type of another one: configuration, elements, modules, frames and racks (`main`)
- $`E, K, R \subset C`$: types of elements, modules and racks (`e`, `k` and `r`)
- $`F`$: possible frames

**Parameters**

- $`a_{ek}`$: modules of type $`k`$ that an element of type $`e`$ needs (`needs`)
- $`b_r`$: frames in a rack of type $`r`$ (`frames`)
- $`l_c`$ and $`u_c`$: smallest and largest number of objects (`fewest` and `most`)
- $`N`$: largest number of all objects together (`most_objects`)

**Variables**

- $`n_c \in \{l_c, \dots, u_c\}`$: number of objects (`number`). It is 1 for the configuration.
- $`v_f \in \{0, 1\}`$: 1 if the frame exists (`use`)
- $`p_{kf} \in \{0, \dots, 6\}`$: modules of type $`k`$ in the frame (`place`)
- $`h_{ef} \in \{0, \dots, 6\}`$: elements of type $`e`$ that have their modules in the frame (`hold`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{c \in C^{main}} n_c \\
\text{s.t.} \quad & \sum_{k} p_{kf} \le 6 v_f && \forall f \\
& p_{kf} = \sum_{e} a_{ek} h_{ef} && \forall k \ne \text{ModuleV},\ f \\
& p_{\text{ModuleII},f} \le 6 p_{\text{ModuleV},f} && \forall f \\
& v_f \le v_{f-1} && \forall f > 1 \\
& n_{\text{Frame}} = \sum_{r} b_r n_r \\
& n_e = \sum_{f} h_{ef} && \forall e \\
& n_k = \sum_{f} p_{kf} && \forall k \\
& n_{\text{Frame}} = \sum_{f} v_f \\
& n_{\text{Element}} = \sum_{e} n_e, \quad n_{\text{Module}} = \sum_{k} n_k, \quad n_{\text{Rack}} = \sum_{r} n_r \\
& \sum_{c \in C^{main}} n_c \le N
\end{aligned}
```

The constraints say, in order:

1. A frame has space for 6 modules.
2. All modules, except for type V, are parts of an element in the same frame.
3. Modules of type II need one of type V in their frame.
4. The first frames are used first. The frames are all equal, so this loses no solution.
5. All racks are full of frames.
6. The next four lines count the objects of each class.
7. There is a limit for all objects.

The objects of a class are all equal, and it doesn't matter in which rack a frame is. So the model only counts them. The original model numbers all objects and decides for each one what it is and where it belongs. That is why the instance in MIPLIB has 50,862 variables.

## Run it

```bash
uv run python miplib/rack_configuration/gamspy_model.py            # 030_e6_cc
uv run python miplib/rack_configuration/gamspy_model.py 030_mii8
```

All instances fit the demo license.

## Results

CPLEX proved all these results.

| Instance | Rule for the instance | Variables | Constraints | Objects | Reference value | Type |
|---|---|---|---|---|---|---|
| `030_e6_cc` (`oocsp-racks030e6cci`) | 6 elements | 316 | 224 | 18 | 18 | Proven |
| `030_ea4_cc` | 4 of type `ElementA` | 316 | 224 | 14 | 14 | Proven |
| `030_f7_cc` (`oocsp-racks030f7cci`) | 7 frames | 316 | 224 | no solution | no solution [1] | Published |
| `030_mii8` | 8 of type `ModuleII` | 316 | 224 | 20 | 20 | Proven |
| `050_e5` | 5 elements | 416 | 294 | 16 | 16 | Proven |
| `050_r1` | 1 rack | 516 | 364 | 6 | 6 | Proven |
| `100_r1` | 1 rack | 1,016 | 714 | 6 | 6 | Proven |

These values are easy to check by hand. For example, 6 elements need at least 6 modules, one rack and its 4 frames. Together with the configuration, these are 18 objects. There is no solution with 7 frames, because racks have 4 or 8.

The names of some instances end with `_cc`. They have the same data as the ones without it. In the original model, they switch on more constraints that help the solver.

## Source

- **Problem and data:** the problem `oocsp_racks` of the [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/oocsp_racks) [2], with an [MIT license](DATA_LICENSE). All files are in the [data](data/) folder, and [instances.csv](instances.csv) has their sources.

References:

1. MIPLIB 2017, instances [`oocsp-racks030e6cci`](https://miplib.zib.de/instance_details_oocsp-racks030e6cci.html) and [`oocsp-racks030f7cci`](https://miplib.zib.de/instance_details_oocsp-racks030f7cci.html).
2. G. Schenner and R. Taupe, model `oocsp_racks`, MiniZinc Challenge 2016.
