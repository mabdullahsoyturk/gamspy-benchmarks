# Winding factor of electrical machines

The coils in an electric motor lie in slots around its axis. Their magnetic field should be a smooth wave, but it also contains waves of higher order, which cause losses and noise. Choose the number of slots so that the waves of order 3 and 5 are as weak as possible, while the main wave stays strong.

This is the instance `windfac` of MINLPLib [1]. The GAMS Model Library takes it from a text by Michna [2].

## Formulation

The strength of each wave is given by its winding factor, which is between -1 and 1. It is the product of two parts:

- **Spread:** the coils of one phase lie in neighboring slots, so their waves are shifted and add up only in part.
- **Span:** each coil is one slot shorter than a pole, so it catches only a part of the wave. This weakens some orders much more than others.

**Sets**

- $`h \in H = \{1, 3, 5\}`$: orders of the waves, where 1 is the main wave

**Parameters**

- $`m`$: phases of the current (`phases` in the code)
- $`a`$: slots by which a coil is shorter than a pole (`shortening`)
- $`\overline{q}`$: most slots for each phase and pole (`max_slots`)
- $`\underline{k}`$: least winding factor of the main wave (`min_factor`)

**Variables**

- $`q \in \{1, \dots, \overline{q}\}`$: slots for each phase and pole (`slots`)
- $`k_h`$: winding factor of the wave of order $`h`$ (`factor`)

**Model**

```math
\begin{aligned}
\min \quad & k_3^2 + k_5^2 \\
\text{s.t.} \quad & k_h = \frac{\sin (h q \alpha / 2)}{q \sin (h \alpha / 2)} \cdot \sin \left( \frac{h \pi}{2} \cdot \frac{m q - a}{m q} \right) && \forall h \in H \\
& k_1 \ge \underline{k}
\end{aligned}
```

A pole has $`m q`$ slots and covers half a wave, so the angle between two slots is $`\alpha = \pi / (m q)`$. The source also has the number of pole pairs and the total number of slots, but they cancel out.

The model is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/winding_factor/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal. The test tries all ten values of $`q`$ and confirms that none is better.

| Instance | Variables | Constraints | Sum of squares | Reference value | Type |
|---|---|---|---|---|---|
| `windfac` | 4 | 3 | 0.254487 | 0.254487 [1] | Published |

Two slots for each phase and pole are best. The main wave has a factor of 0.933, and the waves of order 3 and 5 have -0.5 and 0.067.

## Source

- **Problem:** Michna [2]. We couldn't find the text, so the problem definition is the description and the equations in the GAMS Model Library, checked against the usual formulas for winding factors.
- **Data:** the model [`windfac`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_windfac.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`windfac`](https://www.minlplib.org/windfac.html).
2. M. Michna, *Winding Factor of Electrical Machines* (1984). The GAMS Model Library also names "Gdanska, P" as an author, but that is probably Politechnika Gdańska, the Gdańsk University of Technology.
