# Recursive circle packing

Tubes of different sizes are shipped in containers. Seen from the end, the tubes are rings and a container is a rectangle. A ring can lie inside a larger ring. Pack all rings into the fewest rectangles.

A version of this problem is in MINLPLib, as the instances `ringpack` [1]. The problem and the data are from Gleixner, Maher, Müller and Pedroso [2].

## Formulation

**Sets**

- $`T`$: types of rings
- $`C`$: containers. These are the rectangles and all rings that have room for a smaller ring.
- $`F \subseteq T \times C`$: pairs for which one ring of this type fits into the container (`fits` in the code)
- $`I_h`$: rings that are directly in container $`h`$, and not in another ring in it

**Parameters**

- $`c_t`$: number of rings of a type (`count`)
- $`R_t`$: outer radius of a ring (`outer`)
- $`a_t`$: area of the outer circle, $`\pi R_t^2`$ (`area`)
- $`r_h`$: inner radius of a container that is a ring
- $`W, H`$: width and height of a rectangle
- $`A_h`$: area in a container (`room`)
- $`l_h`$: share of this area that the rings can fill (`largest_share`)

The code solves two models. The first one chooses the container of each ring, for a given number of rectangles.

**Variables of the first model**

- $`n_{th} \ge 0`$, integer: number of rings of type $`t`$ directly in container $`h`$ (`inside`)
- $`u_h \in \{0, 1\}`$: 1 if there is at most one ring directly in the container (`single`)
- $`s \ge 0`$: largest share of a container that is filled (`share`)

**First model**

```math
\begin{aligned}
\min \quad & s \\
\text{s.t.} \quad & \sum_{h : (t,h) \in F} n_{th} = c_t && \forall t \\
& \sum_{t : (t,h) \in F} n_{th} \le 1 + (1 - u_h) \sum_{t \in T} c_t && \forall h \\
& \sum_{t : (t,h) \in F} a_t n_{th} \le A_h (s + u_h) && \forall h \\
& \sum_{t : (t,h) \in F} a_t n_{th} \le A_h (l_h + u_h) && \forall h
\end{aligned}
```

The constraints say, in order:

1. Each ring is in a container.
2. If $`u_h`$ is 1, there is at most one ring in the container. It always fits, so the areas don't matter.
3. The other containers are filled up to the share $`s`$. When this share is small, it is easier to find places for the rings.
4. The containers aren't filled more than the largest share.

The second model finds places for the rings in one container.

**Variables of the second model**

- $`x_i, y_i`$: center of a ring, seen from the center of the container
- $`k \ge 0`$: size of the rings that fit. With 1, they have their real size (`scale`).

**Second model**

```math
\begin{aligned}
\max \quad & k \\
\text{s.t.} \quad & (x_i - x_j)^2 + (y_i - y_j)^2 \ge k^2 (R_i + R_j)^2 && \forall i, j \in I_h, i < j \\
& x_i^2 + y_i^2 \le (r_h - k R_i)^2 && \forall i \in I_h, \text{ if } h \text{ is a ring} \\
& |x_i| + k R_i \le W / 2, \quad |y_i| + k R_i \le H / 2 && \forall i \in I_h, \text{ if } h \text{ is a rectangle}
\end{aligned}
```

The constraints say that two rings don't overlap, and that the rings are in the container.

**The search**

1. Start with the number of rectangles that have the area of all rings, without their holes. No packing can have less.
2. Solve the first model. If CPLEX finds no solution in a short time, add a rectangle. The largest share $`l_h`$ starts at 0.9.
3. Solve the second model for each container, from up to 40 random starts.
4. If the rings don't fit into a container, decrease the largest share $`l_h`$ for all containers of this kind and go back to step 2.

The paper [2] also has one model for everything. It needs a binary variable for each two rings and very many constraints that aren't convex, and the authors couldn't solve even their smallest instance with it. The search here is a heuristic: it can miss places for the rings, and a smaller share isn't always easier. So a packing with fewer rectangles can exist, unless the lower bound is reached.

## Run it

```bash
uv run python minlplib/recursive_circle_packing/gamspy_model.py          # example
uv run python minlplib/recursive_circle_packing/gamspy_model.py s05i1
uv run python minlplib/recursive_circle_packing/gamspy_model.py enum03_R2.0-2.0_V05
```

These instances fit the demo license. [example](data/example.rpa) is a small instance that we made up. An instance needs a full license if one of its containers has more than about 40 rings, as in `s03i1`. The code downloads all other instances when they are first used.

## Results

The sizes are the ones of the first model with the last number of rectangles.

| Instance | Rings | Variables | Constraints | Rectangles | Reference value | Type |
|---|---|---|---|---|---|---|
| `example` | 28 | 50 | 55 | 1 | 1 | Proven |
| `s03i1` | 130 | 169 | 198 | 1 | 1 [2] | Published |
| `s05i1` | 80 | 140 | 158 | 1 | 1 [2] | Published |
| `s16i1` | 177 | 1,327 | 517 | 1 | 1 [2] | Published |
| `s05i2` | 800 | 1,397 | 1,538 | 11 | 10 [2] | Published |
| `enum03_R2.0-2.0_V05` | 56 | 117 | 114 | 17 | 17 | Computed |

For the first four instances, one rectangle is optimal. For `s05i2`, the paper has a better packing, and a proof that at least 8 rectangles are needed.

The paper has no value for `enum03_R2.0-2.0_V05` alone, but counting shows that 17 rectangles are optimal:

- Each of the 8 largest rings fills a rectangle.
- Two of the 12 medium rings never fit into the same rectangle. So if $`a`$ of them are in large rings, the others need $`12 - a`$ rectangles.
- There are 36 small rings. Each medium ring has room for one of them. A large ring has room for two if there is no medium ring in it. A rectangle with a medium ring has room for one more, and a rectangle without other rings has room for four.
- So $`36 - 12 - 2 (8 - a) - (12 - a) = 3a - 4`$ small rings are left, and four of them need a rectangle. The total is lowest for $`a = 8`$, with $`8 + 4 + 5 = 17`$ rectangles.

The value of `ringpack_10_1` on MINLPLib can't be compared. It has two rings of each type of `s05i1`, one rectangle with the sides 10 and 10, and the largest total value of the packed rings as its objective. In MINLPLib's file, every ring that lies in another ring has the value 2.0858, whatever its size. This is the area of the largest ring without its hole, so it looks like a mistake.

## Source

- **Problem:** Gleixner and others [2].
- **Data:** the [instances](https://github.com/mueldgog/RecursiveCirclePacking/tree/b6a99326cc84434445c3c73acbaacfcfa0d51059) of the paper. The repository states no license. The names that start with `s` are from the tube industry, and the ones that start with `enum` are random.

References:

1. MINLPLib, instance [`ringpack_10_1`](https://www.minlplib.org/ringpack_10_1.html).
2. A. Gleixner, S. J. Maher, B. Müller and J. P. Pedroso, ["Price-and-verify: a new algorithm for recursive circle packing using Dantzig–Wolfe decomposition"](https://arxiv.org/abs/1702.07799), *Annals of Operations Research* 284 (2020), 527–555.
