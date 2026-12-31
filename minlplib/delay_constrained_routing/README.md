# Delay-constrained routing

Many demands send traffic through a telecommunication network. Each demand has two possible paths, or sometimes only one, and must choose one. The more traffic a link has, the slower it is, and each demand has a longest allowed delay. Find the cheapest choice of paths.

This is the instance `routingdelay_bigm` of MINLPLib [1], with 331 links and 200 demands.

## Formulation

**Sets**

- $`k \in K`$: demands
- $`i \in P_k`$: paths of a demand
- $`e \in E`$: links. The links of a path are $`E_{ki}`$ (`on_path` in the code).

**Parameters**

- $`c_e, w_e`$: capacity of the link, and cost for each unit of traffic (`capacity` and `cost`)
- $`v_k`$: traffic of the demand (`amount`)
- $`\alpha_k`$: longest allowed delay (`max_delay`)
- $`M_{ki}`$: delay on the path if each demand used all its links at once (`longest`)

**Variables**

- $`z_{ki} \in \{0, 1\}`$: 1 if the demand uses this path (`use`)
- $`s_e \ge 0`$: capacity that isn't used (`spare`)
- $`d_e \ge 0`$: delay on the link (`delay`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{k \in K} \sum_{i \in P_k} \sum_{e \in E_{ki}} w_e v_k z_{ki} \\
\text{s.t.} \quad & \sum_{i \in P_k} z_{ki} = 1 && \forall k \in K \\
& s_e = c_e - \sum_{k, i:\ e \in E_{ki}} v_k z_{ki} && \forall e \in E \\
& d_e s_e \ge 1 && \forall e \in E \\
& \sum_{e \in E_{ki}} d_e \le M_{ki} - (M_{ki} - \alpha_k) z_{ki} && \forall k \in K,\ i \in P_k
\end{aligned}
```

The constraints say, in order:

1. Each demand uses one path.
2. The traffic takes a part of the capacity.
3. The delay on a link is at least $`1 / s_e`$, so a link with little spare capacity is slow.
4. The path that is used is fast enough. For the other path, this is always true.

The third constraint is convex, because both variables are positive. So CPLEX can solve the model to a proven optimum.

The delays are very small numbers, and with them CPLEX didn't finish. So the code has them in thousandths.

The source also has a model where a demand can use more than one path. In this instance, only one is allowed.

## Run it

```bash
uv run python minlplib/delay_constrained_routing/gamspy_model.py
```

The model needs a full license. The numbers are in the folder [data](data), so there is no `instances.csv`.

## Results

CPLEX proved that this solution is optimal.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `routingdelay_bigm` | 1,058 | 1,258 | 146.62557 | 146.62557 [1] | Published |

## Source

- **Problem and data:** Hijazi, Bonami, Cornuéjols and Ouorou [2]. The numbers are from their file `ampl_BigM_data7.dat`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.

References:

1. MINLPLib, instance [`routingdelay_bigm`](https://www.minlplib.org/routingdelay_bigm.html).
2. H. L. Hijazi, P. Bonami, G. Cornuéjols and A. Ouorou, "The Delay Constrained Routing Problem (DCRP)", [minlp.org, problem 63](https://www.minlp.org/library/problem/index.php?i=63) (2009).
