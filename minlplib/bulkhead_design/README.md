# Bulkhead design of an oil tanker

A bulkhead is a wall between two tanks of a ship. It is made of steel plates with vertical folds, which make it stiff. Choose the shape of the folds and the thickness of the plates so that the wall withstands the pressure of the liquid and weighs as little as possible.

This is the instance `shiporig` of MINLPLib [1]. The problem is from a book by Bracken and McCormick [2].

## Formulation

The wall has three panels, one above the other. All have the same folds, but each can have its own thickness. Seen from above, a fold consists of a flat part, the flange, and a slanted part, the web:

```text
  flange
 ________            ________
/        \          /        \      depth
          \________/          \
        web
```

**Sets**

- $`p \in P`$: panels

**Parameters**

- $`l_p`$: height of the panel in cm (`length` in the code)
- $`k_p`$: section modulus that each centimeter of width needs (`bending`). It is $`\gamma h_p l_p^2 / (12 \sigma)`$ with the density of water $`\gamma`$, the height of the water above the middle of the panel $`h_p`$ and the largest stress $`\sigma`$.
- $`\kappa_p`$: thickness that each centimeter between two folds needs (`plate`). It is a constant of the classification society Det Norske Veritas times the square root of the height of the water above the base of the panel.
- $`\eta`$: part of the flange that helps against bending (`flange_effectiveness`)
- $`c`$: extra thickness for rust (`corrosion`), and $`\underline{t}`$: least thickness (`min_thickness`)
- $`B`$: width of the wall (`width`), and $`\varrho`$: density of steel (`steel_density`)

**Variables**

- $`t_p \ge \underline{t}`$: thickness of the plate (`thickness`)
- $`f \ge 0`$, $`w \ge 1`$: width of the flange and the web (`flange` and `web`)
- $`d \ge 0`$: depth of a fold (`depth`)

They give the width of the wall that a flange and a web cover, and the section modulus of each panel:

```math
b = f + \sqrt{w^2 - d^2}, \qquad z_p = \frac{d \, t_p}{2} \left( \eta f + \frac{w}{3} \right)
```

**Model**

```math
\begin{aligned}
\min \quad & \varrho \, \frac{B}{b} (f + w) \sum_{p \in P} l_p t_p \\
\text{s.t.} \quad & z_p \ge k_p b && \forall p \in P \\
& \frac{z_p d}{2} \ge 2.2 \, (k_p b)^{4/3} && \forall p \in P \\
& t_p \ge \kappa_p f + c, \quad t_p \ge \kappa_p w + c && \forall p \in P \\
& w \ge d
\end{aligned}
```

The first constraint limits the bending stress. The second one makes the panel stiff enough. The third line says that the plates themselves don't bulge between the folds. The code divides the objective by 1,000 to get tons.

The model is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/bulkhead_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Weight in tons | Reference value | Type |
|---|---|---|---|---|---|
| `shiporig` | 6 | 13 | 5.54091 | 5.54091 [1] | Published |

It is the best known value on MINLPLib. Only one of the global solvers listed there, LINDO, reports a lower bound that is equal to it.

The flange and the web are both 54.6 cm wide, and the folds are 35.1 cm deep. All three plates have the least thickness of 1.05 cm.

## Source

- **Problem:** Bracken and McCormick [2], chapter 6. We had no access to the book, so the problem definition is the description and the equations in the GAMS Model Library.
- **Data:** the model [`ship`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_ship.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition. That page says that the book doesn't give the effectiveness of the flange, the width of the wall, the extra thickness for rust and the least thickness. The authors of the library estimated them from the solution in the book, or chose them.

References:

1. MINLPLib, instance [`shiporig`](https://www.minlplib.org/shiporig.html).
2. J. Bracken and G. P. McCormick, *Selected Applications of Nonlinear Programming*, John Wiley and Sons, New York (1968).
