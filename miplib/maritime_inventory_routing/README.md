# Maritime inventory routing

A company makes a product at one port, and customers use it at other ports. Each port has a tank. Ships of several classes bring the product from the loading port to the discharging ports, and come back empty. Plan all trips, so that the cost of the trips is as small as possible and no tank gets too full or empty. If a tank at the loading port is full, some production is lost. If a tank at a discharging port is empty, some demand is lost. Both are allowed, but very expensive.

The instances are from the second group of MIRPLib, a library for this problem by D. J. Papageorgiou and others [1, 2]. They have one port in each region, and a ship always loads and unloads its full cargo.

## Formulation

**Sets**

- $`P`$: ports. $`P^+`$ has the loading ports, and all others are discharging ports.
- $`V`$: ship classes
- $`T = \{1, \ldots, H\}`$: days. The labels in the code start with 0.

**Parameters**

- $`\tau_{vpq}`$: days for a trip between a loading and a discharging port (`travel_days`)
- $`c_{vpq}`$: cost of a trip (`trip_cost`). It is the distance times the cost for each km, plus the fee of port $`q`$. Without cargo, a ship pays 20% less for each km.
- $`Q_v`$: cargo of a ship (`cargo`)
- $`n_{vpt}`$: ships that start in the port on the day (`starting`)
- $`\sigma_p`$: 1 for a loading port, and -1 for a discharging port (`sign`)
- $`R_{pt}`$: production or demand from the first day until day $`t`$ (`total_rate`)
- $`S_p`$, $`s^0_p`$: size of the tank, and stock at the start (`capacity`, `first_stock`)
- $`B_p`$: number of ships that can load or unload on a day (`berths`)
- $`g_t = 100 \cdot 0.999^{t-1}`$: cost of a unit of lost production or demand (`price`)
- $`e = 0.01`$: reward for each day that a ship finishes early (`reward`)

**Variables**

- $`x_{vpqt} \in \{0, 1\}`$: 1 if a ship visits port $`p`$ on the day, and then goes to port $`q`$ (`trip`)
- $`l_{vpt} \in \mathbb{Z}_+`$: ships that visit the port on the day, and then leave the service (`last_visit`)
- $`w_{vpt} \in \mathbb{Z}_+`$: ships that wait in the port until the next day (`wait`)
- $`N_{vpt} \in \mathbb{Z}_+`$: visits from the first day until day $`t`$ (`visits`)
- $`a_{pt} \ge 0`$, $`A_{pt} \ge 0`$: lost production or demand on the day, and from the first day until day $`t`$ (`lost`, `total_lost`)
- $`s_{pt} \in [0, S_p]`$: stock at the end of the day

**Model**

We write $`u_{vpt} = \sum_q x_{vpqt} + l_{vpt}`$ for the number of visits on a day (`visit`).

```math
\begin{aligned}
\min \quad & \sum_{v,p,q,t} c_{vpq} x_{vpqt} - e \sum_{v,p,t} (H - t)\, l_{vpt} + \sum_{p,t} g_t a_{pt} \\
\text{s.t.} \quad & u_{vpt} + w_{vpt} = n_{vpt} + w_{vp,t-1} + \sum_{q} x_{vqp,\,t-\tau_{vqp}} && \forall v, p, t \\
& \sum_{v} u_{vpt} \le B_p && \forall p, t \\
& N_{vpt} = N_{vp,t-1} + u_{vpt} && \forall v, p, t \\
& A_{pt} = A_{p,t-1} + a_{pt} && \forall p, t \\
& s_{pt} = s^0_p + \sigma_p \Big( R_{pt} - A_{pt} - \sum_{v} Q_v N_{vpt} \Big) && \forall p, t
\end{aligned}
```

The first constraint follows the ships: a ship that is in a port visits it on this day, or waits. The second one is the limit for the berths. The last three count the visits and the losses, and compute the stock. The objective also has the port fees for the start of all ships, which are constant.

Trips that would end after the last day are not possible. No ship can wait after the last day, so each ship leaves the service at some time, with one more visit.

**Why we count the visits:** the model of MIRPLib computes the stock from the stock of the day before. It has no variables $`N`$ and $`A`$. Both models have the same solutions. But if nothing is lost, the tank only allows a few values for $`N`$, and CPLEX can round these limits to integers. This helps a lot. With the stock of the day before, CPLEX could not solve `LR1_DR02_VC01_V6a` with 120 days in a minute. With the visits it takes a few seconds, and 360 days are not a problem either.

## Solving it in steps

With five ship classes, CPLEX only finds bad solutions of the whole model. The code can plan the ships in steps:

1. Plan the first 60 days. No ship leaves the service yet.
2. Improve this plan. Choose two ship classes, fix the trips of all others, and solve again. Repeat this with half of all pairs.
3. Keep the first 30 days of the plan, and plan the 60 days after them in the same way. Repeat this until the last day.

This finds good plans, but usually not the best one. Some solves stop at their limit, and GAMSPy shows a warning for them.

Each solve has a limit for the work of CPLEX and not for the time, so the results don't depend on how fast the computer is.

## Run it

```bash
uv run python miplib/maritime_inventory_routing/gamspy_model.py                                  # LR1_DR02_VC01_V6a, 120 days
uv run python miplib/maritime_inventory_routing/gamspy_model.py LR1_DR02_VC01_V6a 360
uv run python miplib/maritime_inventory_routing/gamspy_model.py LR1_DR02_VC05_V8a 360 in_steps   # lr1dr02vc05v8a-t360
```

The name has the numbers of loading regions, discharging regions, ship classes and ships. The library uses 120, 180 and 360 days, but other numbers up to 360 work too. The code downloads the data when it is first used. All instances need a full license.

## Results

CPLEX proved the results for `LR1_DR02_VC01_V6a`. For 360 days, this is new: the library has the same value, but only a lower bound of 107,994.

| Instance | Days | Method | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `LR1_DR02_VC01_V6a` | 120 | At once | 2,596 | 1,800 | 33,808.95 | 33,809 [2] | Published |
| `LR1_DR02_VC01_V6a` | 180 | At once | 3,916 | 2,700 | 52,167.21 | 52,167 [2] | Published |
| `LR1_DR02_VC01_V6a` | 360 | At once | 7,876 | 5,400 | 108,141.00 | 108,141 [2] | Published |
| `LR1_DR02_VC05_V8a` | 120 | In steps | 8,640 | 4,680 | 37,233.82 | 36,088 [2] to 36,536.64 [4] | Bounded |
| `LR1_DR02_VC05_V8a` (`lr1dr02vc05v8a-t360`) | 360 | In steps | 26,400 | 14,040 | 123,096.76 | 120,986 [2] to 121,524.59 [3] | Bounded |

The best solutions for `LR1_DR02_VC05_V8a` are not known. The references are the best lower bounds and solutions that we found. Our solutions are 1.9% and 1.3% above these solutions. None of them loses production or demand.

## Source

- **Problem:** the description of the model on MIRPLib [2]. The LP files there have some more details. For example, the last visit of a ship also loads or unloads its cargo and needs a berth.
- **Data:** MIRPLib [2]. The site states no license, so the data is not in this repo, and [instances.csv](instances.csv) has the link. The text files round the distances to two decimals, and the LP files don't. This changes the costs by at most about 0.02.
- **Checks:** our model has the same constraints as the LP files on MIRPLib, after the counts of visits are removed. MIRPLib also has old solutions from 2013. Those for `LR1_DR02_VC01_V6a` with 180 and 360 days have the published cost in our model, and so does the best solution of `lr1dr02vc05v8a-t360` on MIPLIB.

References:

1. D. J. Papageorgiou, G. L. Nemhauser, J. Sokol, M.-S. Cheon and A. B. Keha, "MIRPLib – A library of maritime inventory routing problem instances: survey, core model, and benchmark results", *European Journal of Operational Research* 235(2) (2014), pp. 350-366.
2. [MIRPLib](https://mirplib.scl.gatech.edu/instances), group 2, with a [description of the model](https://mirplib.scl.gatech.edu/sites/default/files/Group2_MIP_Model.pdf).
3. MIPLIB 2017, instance [`lr1dr02vc05v8a-t360`](https://miplib.zib.de/instance_details_lr1dr02vc05v8a-t360.html).
4. N. Sanghikian, R. Meirelles, R. Martinelli and A. Subramanian, "A heuristic algorithm based on beam search and iterated local search for the maritime inventory routing problem", [arXiv:2505.13522v2](https://arxiv.org/abs/2505.13522v2) (2025), Table 3.
