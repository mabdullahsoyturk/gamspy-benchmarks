# Data envelopment analysis

How efficient is a university department, compared to the other ones? Each *unit*, such as a department, uses some inputs, such as money, and makes some outputs, such as graduates. There are several inputs and outputs, and nobody knows how much each of them is worth.

Data envelopment analysis lets every unit choose the weights that are best for itself. With these weights, the score of a unit is the worth of its outputs divided by the worth of its inputs. The only rule is that no unit can have a score of more than 1 with the same weights. If a unit doesn't reach 1 even with its own best weights, others do the same with less.

## Formulation

This model finds the score of one unit $`e`$, so it's solved once for each unit.

**Sets**

- $`u \in U`$: units
- $`i \in I`$: inputs
- $`o \in O`$: outputs

**Parameters**

- $`x_{ui}`$: amount of an input that a unit uses (`used` in the code, and `own_used` for unit $`e`$)
- $`y_{uo}`$: amount of an output that a unit makes (`made` in the code, and `own_made` for unit $`e`$)

**Variables**

- $`v_i \ge 0`$: weight of an input (`input_weight` in the code)
- $`w_o \ge 0`$: weight of an output (`output_weight` in the code)

**Model**

```math
\begin{aligned}
\max\quad & \sum_o y_{eo} w_o \\
\text{s.t.}\quad & \sum_i x_{ei} v_i = 1 \\
& \sum_o y_{uo} w_o \le \sum_i x_{ui} v_i && u \in U
\end{aligned}
```

The score is a fraction, but the first constraint sets the worth of the inputs of unit $`e`$ to 1. This keeps the model linear and doesn't change the best score.

**Many solves:** only the data of unit $`e`$ changes between the solves. The code *freezes* the model, so GAMSPy generates it only once and then changes these numbers. This makes the solves much faster.

## Run it

```bash
uv run python or_library/data_envelopment_analysis/gamspy_model.py           # dea2-out, 50 physics departments
uv run python or_library/data_envelopment_analysis/gamspy_model.py dea4      # 62 city departments that collect taxes
```

All problems fit the demo license.

## Data

| File | Units | Inputs | Outputs |
|---|---|---|---|
| `dea1` | 52 chemistry departments | general and equipment expenditure | undergraduates, taught and research postgraduates |
| `dea2` | 50 physics departments | same as `dea1` | same as `dea1` |
| `dea4` | 62 departments of cities and London boroughs that collect local taxes | total cost | properties that don't belong to the council, tax rebates, summonses, and the net present value of the taxes |

**Research income:** for the university departments, it can be an input, because it's money for research, or an output, because it's a success. So there are two variants of these problems: `dea1-in` and `dea2-in`, or `dea1-out` and `dea2-out`.

**Meaning of the columns:** the files don't have headings. Other sources print the same numbers with headings: [1] for `dea2`, and the R package [MultiplierDEA](https://cran.r-project.org/web/packages/MultiplierDEA/) for `dea4`. The numbers of `dea1` have the same layout as `dea2` and come from the same paper, so we assume that they have the same meaning. In both files, the last four columns are a rating of the research, which isn't used here.

**Not included:** `dea3` has data of pharmacies. We found no source that says what all of its columns mean.

## Results

CPLEX, GAMSPy's default solver for this model, found the best score of every unit.

| Problem | Units | Variables | Constraints | Efficient units | Mean score |
|---|---|---|---|---|---|
| `dea1-in` | 52 | 6 | 53 | 14 | 0.8687 |
| `dea1-out` | 52 | 6 | 53 | 9 | 0.8264 |
| `dea2-in` | 50 | 6 | 51 | 13 | 0.8194 |
| `dea2-out` | 50 | 6 | 51 | 11 | 0.8090 |
| `dea4` | 62 | 5 | 63 | 7 | 0.6990 |

**Published scores for `dea2`:** Cook and Zhu [1] let each department choose if its research income is an input or an output. This is the larger one of our two scores.

- For 44 of the 50 departments, their score and ours are equal.
- For departments 2, 20, 26, 30, 45 and 46, their score is 1, but ours is between 0.57 and 0.93. The tests prove that our scores are right: they find a mix of other departments that has at least the same outputs with less of every input. A later note [2] says that the method of Cook and Zhu can give wrong scores, because its model has a very large number. This is probably the reason.

For the other problems, we found no published scores for this model. The tests prove their scores in the same way.

## Source

- **Instances:** [OR-Library](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/deainfo.html), under the [MIT license](../DATA_LICENSE). `dea1` and `dea2` come from J. E. Beasley, ["Comparing university departments"](https://doi.org/10.1016/0305-0483(90)90064-G), *Omega* 18(2) (1990), 171–183. `dea4` comes from R. G. Dyson and E. Thanassoulis, ["Reducing weight flexibility in data envelopment analysis"](https://doi.org/10.1057/jors.1988.96), *Journal of the Operational Research Society* 39(6) (1988), 563–576.
- **Formulation:** A. Charnes, W. W. Cooper and E. Rhodes, ["Measuring the efficiency of decision making units"](https://doi.org/10.1016/0377-2217(78)90138-8), *European Journal of Operational Research* 2(6) (1978), 429–444.
- [1] **Published scores:** W. D. Cook and J. Zhu, ["Classifying inputs and outputs in data envelopment analysis"](https://doi.org/10.1016/j.ejor.2006.03.048), *European Journal of Operational Research* 180(2) (2007), 692–699, with a [free copy](https://www.deafrontier.net/papers/EJORInputOutput.pdf). The data is in Table 1, and the scores are in Table 2.
- [2] **Wrong scores:** M. Toloo, ["On classifying inputs and outputs in DEA: A revised model"](https://doi.org/10.1016/j.ejor.2008.08.017), *European Journal of Operational Research* 198(1) (2009), 358–360. We only read the abstract.
