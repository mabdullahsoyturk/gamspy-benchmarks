# Boxes on shelves

A shop wants to store all its products in as few bays as possible. A bay is a rack, and we can put up shelves in it at certain heights. Each product has a number of equal boxes, which all go next to each other on one shelf. Decide which shelves to put up, where each product goes, and how its boxes are turned and stacked.

- **Boxes:** all boxes of a product are turned the same way, and stacked without gaps. They can't stick out of the bay at the front.
- **Gaps:** there has to be a gap of 10 mm between two products, and between a product and the side of the bay. Below each shelf, 15 mm have to stay free. A shelf itself is 40 mm thick, so the next shelf is at least 55 mm above the boxes.
- **Shelves:** shelves can be put up at every 50 mm, from 0 to 2,400 mm.
- **Order of the bays:** bays are used in the order of the file, so a bay that stays empty before a used one counts too.
- **Top shelf:** the boxes on the highest shelf can reach the largest height that is available for the bay. We assume that they don't need a gap there, because the source only mentions gaps below shelves.

The two problems in OR-Library have 6,000 products and 350 bays, which is far too much for this model. But each product belongs to a *family*, such as toys. So we solve smaller problems: store the products of one family, in the first bays of the file.

## Formulation

[data_loader.py](data_loader.py) lists the useful ways to stack each product. Such an *option* has a width and a height. A higher stack is only useful if it is narrower. The loader also fills shelf after shelf with a simple rule, to find a number of bays that is certainly enough.

**Sets**

- $`b \in B`$: bays
- $`k, l \in K`$: possible shelves, from low to high
- $`p \in P`$: products
- $`o \in O`$: options, and $`O_p \subseteq O`$: options of product $`p`$ (`option_of` in the code)
- $`F`$: combinations $`(o, b, k)`$ where option $`o`$ fits on shelf $`k`$ in bay $`b`$, if there is no other shelf (`fits` in the code)
- $`G`$: combinations $`(o, k, l)`$ where option $`o`$ on shelf $`k`$ leaves no space for the higher shelf $`l`$ (`blocks` in the code)

**Parameters**

- $`w_o`$, $`h_o`$: width and height of option $`o`$, with the gap to the next product (`product_gap` in the code) and the space for the next shelf (`space_between`)
- $`W_b`$: width for products and their gaps in bay $`b`$ (`room` in the code). This is the width of the bay without the gaps at the sides, and with one more gap, because the last product on a shelf doesn't need one.
- $`H_b`$: height that is available in bay $`b`$, with the space for one more shelf

**Variables**

- $`u_b \in \{0, 1\}`$: 1 if bay $`b`$ is used (`use` in the code)
- $`y_{bk} \in \{0, 1\}`$: 1 if shelf $`k`$ is put up in bay $`b`$ (`shelf` in the code)
- $`x_{obk} \in \{0, 1\}`$: 1 if a product is stored as option $`o`$ on shelf $`k`$ in bay $`b`$ (`store` in the code)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{b \in B} u_b \\
\text{s.t.} \quad & \sum_{(o,b,k) \in F:\ o \in O_p} x_{obk} = 1 && \forall p \in P \\
& \sum_{o:\ (o,b,k) \in F} w_o x_{obk} \le W_b y_{bk} && \forall b \in B,\ k \in K \\
& \sum_{o:\ (o,b,k) \in F,\ (o,k,l) \in G} w_o x_{obk} \le W_b (1 - y_{bl}) && \forall b \in B,\ k < l \\
& y_{bk} \le u_b && \forall b \in B,\ k \in K \\
& u_b \le u_{b-1} && \forall b \in B,\ b > 1 \\
& \sum_{(o,k):\ (o,b,k) \in F} w_o h_o x_{obk} \le W_b H_b u_b && \forall b \in B \\
& u_b, y_{bk}, x_{obk} \in \{0, 1\}
\end{aligned}
```

- **The first constraint** stores each product once.
- **The second one** limits the width of the products on a shelf. Nothing can be on a shelf that isn't put up.
- **The third one** limits the height. If shelf $`l`$ is put up, the products on a lower shelf $`k`$ can't be so high that they get in its way.
- **The next two** say that only used bays have shelves, and that bays are used in order.
- **The last one** isn't needed for a correct solution, but it helps the solver a lot. Seen from the front, the products in a bay can't cover more than its area.

## Run it

```bash
uv run python or_library/boxes_on_shelves/gamspy_model.py              # baytp1-48, fits the demo license
uv run python or_library/boxes_on_shelves/gamspy_model.py baytp1-34    # needs a full license
```

[instances.csv](instances.csv) lists four files. `products` and `shelves` are for both problems. `baytp1` has 350 equal bays, and the bays in `baytp2` have different sizes. A name such as `baytp1-34` stands for the bays in `baytp1` and the products of family 34. There are 67 families, with 3 to 605 products.

## Results

CPLEX, GAMSPy's default solver for this model, solved every problem in this table to proven optimality. *Bays in the model* is the number that the simple rule needs.

| Problem | Products | Bays in the model | Variables | Constraints | Bays used | Reference value | Type |
|---|---|---|---|---|---|---|---|
| `baytp1-63` | 3 | 1 | 454 | 1,278 | 1 | 1 | Proven |
| `baytp1-42` | 5 | 1 | 739 | 1,280 | 1 | 1 | Proven |
| `baytp2-42` | 5 | 2 | 1,357 | 2,556 | 2 | 2 | Proven |
| `baytp1-48` | 6 | 1 | 1,216 | 1,281 | 1 | 1 | Proven |
| `baytp2-48` | 6 | 1 | 1,086 | 1,281 | 1 | 1 | Proven |
| `baytp1-26` | 8 | 2 | 2,368 | 2,559 | 1 | 1 | Proven |
| `baytp2-26` | 8 | 2 | 2,254 | 2,559 | 2 | 2 | Proven |
| `baytp1-34` | 31 | 2 | 10,168 | 2,582 | 2 | 2 | Proven |
| `baytp1-64` | 28 | 4 | 14,412 | 5,131 | 3 | 3 | Proven |

For families with up to 8 products, the tests get the same results with a separate method that tries all sets of products.

`baytp1-53` has 26 products, and is much harder. With 6 bays, its model has 21,552 variables and 7,681 constraints. After 30 minutes, CPLEX had stored the products in 6 bays, and had proven that at least 5 are needed. That is a gap of 17%.

There are no published values for single families. For all 6,000 products, the heuristics of Hoare and Beasley need 270 bays of `baytp1` and 309 bays of `baytp2` [1, Table 1]. If the products of each family have to stay together, they need 280 and 336 bays.

## Source

- **Instances:** [OR-Library, boxes on shelves](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/boxinfo.html), under the [MIT license](../DATA_LICENSE).
- **Origin:** N. P. Hoare and J. E. Beasley, ["Placing boxes on shelves: a case study"](https://doi.org/10.1057/palgrave.jors.2601130), *Journal of the Operational Research Society* 52(6) (2001), 605–614.
- **Formulation:** our own.

References:

1. An [earlier version](http://web.archive.org/web/20000824112712/http://mscmga.ms.ic.ac.uk:80/jeb/boxes.pdf) of the same paper, from July 2000.
