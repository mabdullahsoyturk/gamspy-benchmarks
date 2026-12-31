# Container loading

Load boxes into containers. The boxes can be turned, but they can't overlap. There are two versions of the problem:

- **Several containers:** load all boxes into as few containers as possible.
- **One container:** choose which boxes to load, so that as much of the container as possible is filled.

The model doesn't check that boxes are supported from below. If they have to be, more containers can be needed: 10 instead of 9 for `thpack9-2` [1, Table 5].

## Formulation

The model decides where the corner of each box is that is closest to the corner $`(0, 0, 0)`$ of the container. Boxes can be pushed towards that corner until they touch another box or a side of the container. So only some positions matter: 0, and the sums of sizes of other boxes. [data_loader.py](data_loader.py) lists them.

A *shape* is a box turned in some way. Some boxes can't be turned freely, because only some of their sides can be vertical.

**Sets**

- $`c \in C`$: containers
- $`t \in T`$: types of boxes
- $`s \in S`$: shapes, and $`S_t \subseteq S`$: shapes of a box of type $`t`$ (`shape_of` in the code)
- $`x \in X`$, $`y \in Y`$, $`z \in Z`$: positions along each side of the container
- $`F`$: combinations $`(s, x, y, z)`$ where shape $`s`$ stays in the container if it starts at $`(x, y, z)`$ (`fits` in the code)
- $`F_{uvw} \subseteq F`$: combinations where the shape lies over the point $`(u, v, w)`$ (`covers_x`, `covers_y` and `covers_z` in the code)

**Parameters**

- $`n_t`$: number of boxes of type $`t`$ (`count` in the code)
- $`a_s`$: share of the volume of a container that shape $`s`$ takes (`share` in the code)

**Variables**

- $`p_{csxyz} \in \{0, 1\}`$: 1 if a box with shape $`s`$ starts at $`(x, y, z)`$ in container $`c`$ (`place` in the code)
- $`u_c \in \{0, 1\}`$: 1 if container $`c`$ is used (`use` in the code)

**Model for several containers**

```math
\begin{aligned}
\min \quad & \sum_{c \in C} u_c \\
\text{s.t.} \quad & \sum_{c \in C} \sum_{(s,x,y,z) \in F:\ s \in S_t} p_{csxyz} = n_t && \forall t \in T \\
& \sum_{(s,x,y,z) \in F_{uvw}} p_{csxyz} \le u_c && \forall c \in C,\ u \in X,\ v \in Y,\ w \in Z \\
& \sum_{(s,x,y,z) \in F} a_s p_{csxyz} \le u_c && \forall c \in C \\
& u_c \le u_{c-1} && \forall c \in C,\ c > 1 \\
& p_{csxyz}, u_c \in \{0, 1\}
\end{aligned}
```

The first constraint loads all boxes. The second one says that at most one box lies over each point, which prevents overlaps. Checking the listed points is enough: if two boxes overlap, take the larger of their two starting positions along each side. Both boxes lie over that point, and it is always a listed one. The last two constraints aren't needed for a correct solution, but they help the solver: the boxes in a container can't have a larger volume than the container, and containers are used in order.

**Model for one container**

Here $`C`$ has a single container. The objective is the filled share of its volume, and the first constraint becomes $`\le n_t`$, because boxes can be left out:

```math
\max \quad \sum_{c \in C} \sum_{(s,x,y,z) \in F} a_s p_{csxyz}
```

## Run it

```bash
uv run python or_library/container_loading/gamspy_model.py             # thpack9-10, fits the demo license
uv run python or_library/container_loading/gamspy_model.py thpack9-8   # needs a full license
```

[instances.csv](instances.csv) lists nine files:

- `thpack9` contains 47 problems with several containers. `thpack9-8` is problem 8.
- `thpack1` to `thpack7` contain 100 problems each, and `thpack8` contains 15. All of these have one container.

In problems 18, 19 and 20 of `thpack9`, one line has seven numbers instead of eight. The number that says whether the second side can be vertical is missing. The loader assumes that it can, as for all other boxes in the file.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem below to proven optimality. OR-Library lists no reference values, but Kurpel et al. [1] do.

| Problem | Boxes | Types | Variables | Constraints | Containers | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `thpack9-2` | 70 | 2 | 24,187 | 6,556 | 9 | 9 [1] | Published |
| `thpack9-6` | 103 | 3 | 3,600 | 746 | 10 | 10 [1] | Published |
| `thpack9-7` | 103 | 3 | 2,400 | 610 | 16 | 16 [1] | Published |
| `thpack9-8` | 103 | 3 | 5,382 | 878 | 4 | 4 [1] | Published |
| `thpack9-10` | 110 | 2 | 1,485 | 661 | 55 | 55 [1] | Published |
| `thpack9-13` | 95 | 3 | 17,632 | 4,410 | 25 | 25 [1] | Published |
| `thpack9-17` | 95 | 3 | 50,950 | 7,282 | 7 | 7 [1] | Published |
| `thpack9-36` | 84 | 2 | 10,526 | 8,247 | 14 | 14 [1] | Published |

### Problems that are too large

The model has a variable for each position of each shape in each container. That works if the boxes are large compared to the container, or if their sizes have few different sums.

The problems with one container are not like that. The smallest model, for `thpack8-11`, already has 293,317 variables, and each box lies over hundreds of points. For 711 of the 715 problems, there are more than a million variables. So this model isn't practical for them, and none of them is in the table. The tests check this version on small examples instead.

## Source

- **Instances:** [OR-Library, container loading](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/thpackinfo.html), under the [MIT license](../DATA_LICENSE). They were contributed by M. S. W. Ratcliff.
- **Origin:** N. Ivancic, K. Mathur and B. B. Mohanty, "An integer-programming based heuristic approach to the three-dimensional packing problem", *Journal of Manufacturing and Operations Management* 2 (1989), 268–298, for `thpack9`. OR-Library lists the sources of the other files.
- **Formulation:** based on L. Junqueira, R. Morabito and D. S. Yamashita, ["Three-dimensional container loading models with cargo stability and load bearing constraints"](https://doi.org/10.1016/j.cor.2010.07.017), *Computers & Operations Research* 39(1) (2012), 74–85. The model for several containers is close to the one of Kurpel et al. [1].

References:

1. D. V. Kurpel, C. T. Scarpin, J. E. Pécora Junior, C. M. Schenekemberg and L. C. Coelho, ["The exact solutions of several types of container loading problems"](https://doi.org/10.1016/j.ejor.2019.12.012), *European Journal of Operational Research* 284(1) (2020), 87–107. The values are from Tables 4 and 5 of the [working paper](https://www.cirrelt.ca/documentstravail/cirrelt-2018-26.pdf).
