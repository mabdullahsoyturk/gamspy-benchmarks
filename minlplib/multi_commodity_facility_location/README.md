# Multi-commodity facility location

Factories make several products and send them to customers through warehouses. Each customer gets everything from one warehouse. A warehouse costs a fixed amount, and handling gets more and more expensive when a lot goes through it. Choose which warehouses are opened and which customers they serve, so that the total cost is as low as possible.

These are the instances `fac1`, `fac2` and `fac3` of MINLPLib [1].

## Formulation

**Sets**

- $`f \in F`$: factories
- $`w \in W`$: warehouses
- $`c \in C`$: customers
- $`p \in P`$: products

**Parameters**

- $`S_{fp}`$: amount that a factory can make (`supply` in the code)
- $`D_{cp}`$: amount that a customer needs (`demand`)
- $`t_{fwcp}`$: cost to ship a unit from the factory through the warehouse to the customer (`shipping_cost`)
- $`g_w`$: cost to open a warehouse (`fixed_cost`)
- $`h_w`$ and $`e`$: factor and exponent of the handling cost (`handling_cost` and `data.exponent`)
- $`L_w, U_w`$: least and most amount that goes through an open warehouse (`least` and `most`)

**Variables**

- $`x_{fwcp} \ge 0`$: amount that is shipped (`ship`)
- $`y_{wc} \in \{0, 1\}`$: 1 if the warehouse serves the customer (`serve`)
- $`z_w \in \{0, 1\}`$: 1 if the warehouse is opened (`is_open`)
- $`v_w \ge 0`$: amount that goes through the warehouse (`handled`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{w \in W} \left( g_w z_w + h_w v_w^e \right) + \sum_{f \in F} \sum_{w \in W} \sum_{c \in C} \sum_{p \in P} t_{fwcp} x_{fwcp} \\
\text{s.t.} \quad & \sum_{w \in W} \sum_{c \in C} x_{fwcp} \le S_{fp} && \forall f \in F, p \in P \\
& \sum_{w \in W} y_{wc} = 1 && \forall c \in C \\
& \sum_{f \in F} x_{fwcp} = D_{cp} y_{wc} && \forall w \in W, c \in C, p \in P \\
& v_w = \sum_{f \in F} \sum_{c \in C} \sum_{p \in P} x_{fwcp} && \forall w \in W \\
& L_w z_w \le v_w \le U_w z_w && \forall w \in W
\end{aligned}
```

The constraints say, in order:

1. A factory can't ship more than it makes.
2. One warehouse serves a customer.
3. This warehouse delivers all products that the customer needs.
4. This is the definition of the amount that goes through a warehouse.
5. Only open warehouses are used, and only within their limits.

The exponent is 2.5 in `fac1` and `fac2`, and 2 in `fac3`. The handling cost is convex, so a local optimum of the relaxed model is a global one, and branch and bound finds the best solution.

## Run it

```bash
uv run python minlplib/multi_commodity_facility_location/gamspy_model.py
```

This solves `fac3`. Add the name of another instance to solve that one. All instances fit the demo license.

The numbers are in [data_loader.py](data_loader.py) and in the folder [data](data), so there is no `instances.csv`.

## Results

The solver is SBB, GAMSPy's default for this model, with a gap of 0.

| Instance | Variables | Constraints | Cost | Reference value | Type |
|---|---|---|---|---|---|
| `fac1` | 24 | 20 | 160,912,612.35 | 160,912,612.4 [1] | Published |
| `fac2` | 69 | 36 | 331,837,498.18 | 331,837,498.2 [1] | Published |
| `fac3` | 69 | 36 | 31,982,309.85 | 31,982,309.85 [1] | Published |

The instances `fac2` and `fac3` only differ in the exponent, but their best solutions are different. With 2.5, handling is so expensive that all three warehouses are opened, and each one serves one customer. With 2, two warehouses are enough.

## Source

- **Problem and data:** the files [`facility1.dat`](https://web.archive.org/web/2012id_/http://titan.princeton.edu:80/MINOPT/modlib/Tests/facility1.dat), `facility2.dat` and `facility3.dat` of the MINOPT Model Library, in the Internet Archive. They state no license. Only the numbers are used here, and the model is written from the problem definition. The instances on MINLPLib [1], which has a CC-BY 4.0 license, are the same problems. The files only say that this is a "multi-commodity capacity facility location-allocation" problem, so the names of the sets and numbers are our reading of the model. They also limit each shipment to 300 or 1,000 units. We leave this out, because no factory makes that much of a product.

References:

1. MINLPLib, instances [`fac1`](https://www.minlplib.org/fac1.html), [`fac2`](https://www.minlplib.org/fac2.html) and [`fac3`](https://www.minlplib.org/fac3.html).
