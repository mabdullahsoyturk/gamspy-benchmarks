# Coil spring design

A coil spring must carry a load of 1,000 pounds without breaking and fit into a given space. Choose one of eleven wires, the number of coils and the width of the spring, so that the spring needs as little steel as possible.

This is the problem of the instance `spring` of MINLPLib [1]. The GAMS Model Library takes it from a paper by Sandgren [2].

## Formulation

**Sets**

- $`w \in W`$: wires

**Parameters**

- $`\delta_w`$: diameter of wire $`w`$ in inches (`diameter` in the code)
- $`P_0`$, $`P`$: load at rest and largest load in pounds (`preload` and `max_load`)
- $`\Delta_0`$: most deflection under the load at rest (`max_deflection`)
- $`\Delta`$: least deflection between the two loads (`stroke`)
- $`L`$: longest spring without a load (`max_length`)
- $`B`$: largest outer diameter (`max_diameter`)
- $`S`$: largest shear stress (`max_stress`)
- $`G`$: shear modulus of the steel (`shear_modulus`)
- $`\overline{N}`$: most active coils (`max_coils`)

**Variables**

- $`y_w \in \{0, 1\}`$: 1 if wire $`w`$ is used (`choose`)
- $`N \in \{1, \dots, \overline{N}\}`$: number of active coils (`coils`)
- $`d`$: diameter of the wire (`wire`)
- $`D`$: diameter of the spring, measured between the centers of the wire (`coil`)
- $`f`$: deflection for each pound of load (`give`)

**Model**

```math
\begin{aligned}
\min \quad & \pi D (N + 2) \cdot \frac{\pi d^2}{4} \\
\text{s.t.} \quad & \sum_{w \in W} y_w = 1, \quad d = \sum_{w \in W} \delta_w y_w \\
& f = \frac{8 N D^3}{G d^4} \\
& \frac{8 P D}{\pi d^3} \left( \frac{4 C - 1}{4 C - 4} + \frac{0.615}{C} \right) \le S \quad \text{with } C = D / d \\
& P f + 1.05 (N + 2) d \le L \\
& D + d \le B \\
& \frac{\Delta}{P - P_0} \le f \le \frac{\Delta_0}{P_0} \\
& D \ge 1.1 d, \quad D \ge 2 \min_{w \in W} \delta_w
\end{aligned}
```

The objective is the length of the wire times its cross section. The two extra coils are the ends of the spring, which don't deflect.

The constraints say, in order:

1. One of the wires is used.
2. This is the usual formula for the deflection of a coil spring.
3. The wire withstands the largest load. The term in parentheses is Wahl's factor. It adds the stress that comes from bending the wire.
4. Under the largest load, the coils still have small gaps between them, and the spring without a load isn't too long.
5. The spring isn't too wide.
6. The spring gives way enough between the two loads, but not too much under the load at rest.
7. The spring is wider than its wire. These limits only keep the formulas defined.

The model is nonconvex, and the solver looks for a local optimum.

## Run it

```bash
uv run python minlplib/coil_spring_design/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

SBB, GAMSPy's default solver for this model, found a solution but can't prove that it is optimal. There are only 1,100 combinations of wire and number of coils, so the test tries them all and confirms that none is better.

| Instance | Variables | Constraints | Volume in cubic inches | Reference value | Type |
|---|---|---|---|---|---|
| `spring` | 15 | 7 | 2.65856 | 2.65856 (0.846244 [1] times π) | Published |

The best spring has 9 active coils of wire that is 0.283 inches thick, and it is 1.506 inches wide on the outside ($`D = 1.223`$).

The instance computes the volume as $`\frac{N + 2}{2} \pi D d^2`$ in the GAMS Model Library, and as the same expression with $`\frac{1}{4} \pi`$ instead of $`\frac{1}{2} \pi`$ on MINLPLib. The correct factor is $`\frac{1}{4} \pi^2`$. This only scales the objective, so all three have the same best spring. The test multiplies the value on MINLPLib by π before comparing.

## Source

- **Problem:** Sandgren [2]. We had no access to the paper, so the problem definition is the description and the equations in the GAMS Model Library, checked against the usual formulas for coil springs.
- **Data:** the model [`spring`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_spring.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition. The largest number of coils, 100, is from the instance on MINLPLib. It has no effect, because springs with so many coils are too long.

References:

1. MINLPLib, instance [`spring`](https://www.minlplib.org/spring.html).
2. E. Sandgren, "Nonlinear Integer and Discrete Programming in Mechanical Design Optimization", *Journal of Mechanical Design* 112 (1990), pages 223-229.
