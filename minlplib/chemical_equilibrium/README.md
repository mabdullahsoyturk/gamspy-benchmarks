# Chemical equilibrium of a gas mixture

A hot mixture of hydrogen, nitrogen and oxygen forms ten compounds, such as water and nitrogen gas. Find how much of each compound there is. In equilibrium, the mixture has the least free energy.

This is the instance `chem` of MINLPLib [1]. The problem is from a book by Bracken and McCormick [2]. The mixture is what burning hydrazine (N₂H₄) in oxygen gives, at 3,500 K and 750 psi.

## Formulation

**Sets**

- $`c \in C`$: compounds
- $`e \in E`$: elements

**Parameters**

- $`a_{ec}`$: atoms of element $`e`$ in one molecule of compound $`c`$ (`atoms` in the code)
- $`b_e`$: moles of element $`e`$ in the mixture (`supply`)
- $`g_c`$: free energy of a mole of compound $`c`$, divided by the gas constant and the temperature (`free_energy`)
- $`P`$: pressure on the mixture (`pressure`)
- $`l = 0.001`$: least amount of each compound (`least_amount`)

**Variables**

- $`x_c`$: moles of compound $`c`$ in the mixture (`amount`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{c \in C} x_c \left( g_c + \ln P + \ln \frac{x_c}{\sum_{d \in C} x_d} \right) \\
\text{s.t.} \quad & \sum_{c \in C} a_{ec} x_c = b_e && \forall e \in E \\
& x_c \ge l && \forall c \in C
\end{aligned}
```

The constraint says that every atom is in some compound. The fraction in the objective is the share of compound $`c`$ in the mixture, so together with the pressure it gives the partial pressure of the compound.

The least amount keeps the logarithms finite. The model is convex, so every local optimum is a global one.

## Run it

```bash
uv run python minlplib/chemical_equilibrium/gamspy_model.py
```

It fits the demo license.

There is only one instance, so there is no `instances.csv`. The numbers are in [data_loader.py](data_loader.py).

## Results

CONOPT, GAMSPy's default solver for this model, found a local optimum.

| Instance | Variables | Constraints | Free energy | Reference value | Type |
|---|---|---|---|---|---|
| `chem` | 10 | 3 | -47.7065 | -47.7065 [1] | Published |

The mixture is mostly water (0.785 moles) and nitrogen gas (0.485 moles).

Two choices in the source affect the value a little:

- **Least amount:** NH is at its limit of 0.001 moles. With a limit of 0.000001, there are 0.00069 moles of NH and the energy is -47.7066.
- **Pressure:** the source converts 750 psi to 52.7 kilograms of force per square centimeter. With 51.0, which is the pressure in atmospheres, the energy is -47.761.

## Source

- **Problem:** Bracken and McCormick [2].
- **Data:** the model [`chem`](https://www.gams.com/latest/gamslib_ml/libhtml/gamslib_chem.html) in the GAMS Model Library, © GAMS Development Corporation. Its page states no license for the data. Only the numbers are used here, and the model is written from the problem definition.

References:

1. MINLPLib, instance [`chem`](https://www.minlplib.org/chem.html).
2. J. Bracken and G. P. McCormick, *Selected Applications of Nonlinear Programming*, John Wiley and Sons, New York (1968), chapter 5, pages 48-49.
