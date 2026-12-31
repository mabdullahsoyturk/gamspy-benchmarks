# Lot sizing

A machine makes several products, and customers need some of each product in every period. When should the machine make how much of each product?

- **Large lots:** each time the machine starts a product, it needs a setup, which costs money and time. Large lots need fewer setups.
- **Small lots:** units that are made too early must be stored, which costs money too.
- **Limited time:** setups and production share the same machine time, so not every product can get its best lots.

This is the *capacitated lot sizing problem with setup times*. A setup is only valid for one period.

## Formulation

**Sets**

- $`i \in I`$: products
- $`t \in T`$: periods, in order

**Parameters**

- $`d_{it}`$: demand (`demand` in the code)
- $`C`$: machine time in each period (`capacity` in the code)
- $`a_i`$: machine time for one unit (`unit_time` in the code)
- $`b_i`$: machine time for a setup (`setup_time` in the code)
- $`f_i`$: cost of a setup (`setup_cost` in the code)
- $`h_i`$: cost to store one unit for one period (`holding_cost` in the code)
- $`u_{it} = \min\{(C - b_i) / a_i,\ \sum_{r \ge t} d_{ir}\}`$: largest useful amount (`most` in the code)

**Variables**

- $`y_{it} \in \{0, 1\}`$: 1 if the machine is set up for product $`i`$ in period $`t`$ (`setup` in the code)
- $`x_{it} \ge 0`$: units made (`produce` in the code)
- $`s_{it} \ge 0`$: units in stock at the end of the period (`stock` in the code)

**Model**

```math
\begin{aligned}
\min\quad & \sum_{i,t} (f_i y_{it} + h_i s_{it}) \\
\text{s.t.}\quad & s_{i,t-1} + x_{it} = d_{it} + s_{it} && i \in I,\ t \in T \\
& \sum_i (a_i x_{it} + b_i y_{it}) \le C && t \in T \\
& x_{it} \le u_{it} y_{it} && i \in I,\ t \in T \\
& s_{i,t-1} \ge d_{it} (1 - y_{it}) && i \in I,\ t \in T,\ d_{it} > 0
\end{aligned}
```

- **Stock:** what was in stock and what is made covers the demand, and the rest is the new stock. There is no stock at the start, so $`s_{i0} = 0`$.
- **Time:** all setups and all production of a period must fit into the machine time.
- **Setups:** without a setup, a product can't be made.
- **Demand without a setup:** it must come from the stock. This follows from the other rules, but it gives the solver a much better lower bound. For `X11117A`, the linear relaxation rises from 1,665.9 to 8,375.1, and the optimum is 8,375.8.

## Run it

```bash
uv run python or_library/lot_sizing/gamspy_model.py            # example, 3 products, 8 periods
uv run python or_library/lot_sizing/gamspy_model.py X11117A    # 10 products, 20 periods
uv run python or_library/lot_sizing/gamspy_model.py G30        # 6 products, 15 periods
uv run python or_library/lot_sizing/gamspy_model.py X31117A    # 30 products, 20 periods
```

All problems below except `G72` fit the demo license. [example](data/example.dat) is a small problem that we made up. The code downloads the others when they are first used.

## Data

OR-Library lists this problem, but it has no data for it. It only links to Wolsey's library LOTSIZELIB, which is no longer available. Six problems of that library come from the collection of Trigeiro, Thomas and McClain. So we use this collection. The problems start with `X` or `G`, and the table shows the names that LOTSIZELIB gave to some of them.

The second line of each file is a production cost of 1 for each unit. The best plan makes exactly what is needed, so this only adds the total demand to its cost, and the model leaves it out.

## Results

CPLEX, GAMSPy's default solver for this model, solved all problems in this table to proven optimality.

| Problem | LOTSIZELIB | Products | Periods | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `example` | | 3 | 8 | 72 | 76 | 416 | 416 | Proven |
| `X11117A` | | 10 | 20 | 600 | 598 | 8,375.8 | 8,375.8 [1] | Published |
| `X11228A` | | 10 | 20 | 600 | 600 | 25,721.1 | 25,721.1 [1] | Published |
| `X11418E` | | 10 | 20 | 600 | 597 | 71,384.5 | 71,384.5 [1] | Published |
| `X12129B` | | 10 | 20 | 600 | 598 | 8,641.4 | 8,641.4 [1] | Published |
| `X21117A` | | 20 | 20 | 1,200 | 1,181 | 18,631.0 | 18,631.0 | Proven |
| `X31117A` | | 30 | 20 | 1,800 | 1,767 | 27,521.7 | 27,521.7 | Proven |
| `G30` | | 6 | 15 | 270 | 279 | 37,809 | 37,809 [2] | Published |
| `G53` | `tr12-15` | 12 | 15 | 540 | 546 | 74,634 | 74,634 [2] | Published |
| `G57` | `tr24-15` | 24 | 15 | 1,080 | 1,069 | 136,509 | 136,509 [2] | Published |
| `G62` | `tr6-30` | 6 | 30 | 540 | 562 | 61,746 | 61,746 [2] | Published |
| `G69` | `tr12-30` | 12 | 30 | 1,080 | 1,098 | 130,596 | 130,596 [2] | Published |
| `G72` | `tr24-30` | 24 | 30 | 2,160 | 2,164 | 287,929 | 287,929 [2] | Published |

- **Production cost:** the study [1] includes it, so its values are higher by the total demand. For `X11117A`, it has 26,228.8 = 8,375.8 + 17,853.
- **`G30`:** LOTSIZELIB's `tr6-15` is this problem with a machine time of 1 for all units. Its optimal value is 37,721 [2], so it isn't comparable.
- **More than 15 products:** the study's values [1] for these problems don't fit the data. For `X21117A`, its cost would be 18,537, but even the linear relaxation of our model needs 18,631. Files with more than 15 products have two tables for the demand, so the study may have read them in another way. Our values for `G57` and `G72` agree with [2], and these files have two tables as well.

## Source

- **Problem list:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/lotsizeinfo.html).
- **Origin of the data:** W. W. Trigeiro, L. J. Thomas and J. O. McClain, ["Capacitated lot sizing with setup times"](https://doi.org/10.1287/mnsc.35.3.353), *Management Science* 35(3) (1989), 353–366.
- **Files:** a [copy on GitHub](https://github.com/sabrina-faria/breaking-simmetry-lotsizing/tree/17f665fc4b9f1ed2b025c1b3cc74b683e3e1d1d0/data). It states no license.
- [1] **Values for `X` problems:** [results for the capacitated lot sizing problem](https://github.com/lost-ufpb/clsp_sc_study/blob/f6ad8078cdd26867138fea1afbf10c6b816272e8/2.detailed_results/CLSP/CLSP_600s.csv) from the supplement of "A comparison of formulations for the capacitated lot-sizing problem with setup carryover".
- [2] **Values for `G` problems:** S. A. de Araujo, B. De Reyck, Z. Degraeve, I. Fragkos and R. Jans, ["Period decompositions for the capacitated lot sizing problem with setup times"](https://doi.org/10.1287/ijoc.2014.0636), *INFORMS Journal on Computing* 27(3) (2015), 431–448, with a [free copy](https://discovery.ucl.ac.uk/1456213/2/De_Reyck.INFORMS_JoC_Paper-2.pdf).
- **Names in LOTSIZELIB:** G. Belvaux and L. A. Wolsey, ["bc-prod: a specialized branch-and-cut system for lot-sizing problems"](https://doi.org/10.1287/mnsc.46.5.724.12048), *Management Science* 46(5) (2000), 724–738. `G69` is also in [MIPLIB 2017](https://miplib.zib.de/instance_details_tr12-30.html).
