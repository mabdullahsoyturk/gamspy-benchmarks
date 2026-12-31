# Cascading tanks

Water flows through three tanks in a row. There is a valve before the first tank and a valve behind each tank. All tanks are nearly empty at the start. Move the valves so that the water soon reaches the wanted level in all tanks and stays there.

The difficulty is that the second and the third tank get their water from an inlet in the middle of the wall. While the water is below the inlet, it doesn't matter for the tank before. As soon as it is above, it pushes back and slows down the flow.

This is the instance `casctanks` of MINLPLib [1].

## Formulation

The time is divided into 20 steps, and the model also chooses their lengths.

**Sets**

- $`i \in I = \{1, 2, 3\}`$: tanks. Valve $`i`$ is behind tank $`i`$, and valve 0 is before tank 1.
- $`t \in \{0, \dots, 20\}`$: points in time. Step $`t`$ ends at the point $`t`$.

**Parameters** (constants at the top of [gamspy_model.py](gamspy_model.py))

- $`A = 2`$: area of a tank (`AREA`)
- $`H = 0.5`$: height of the inlet of the second and the third tank (`INLET`)
- $`k = 0.1`$: flow for an opening of 1 and a level difference of 1 (`VALVE`)
- $`L^* = 0.75`$: wanted level (`WANTED`)

**Variables**

- $`0.05 \le L_{it} \le 1`$: level of the water (`level`)
- $`0.25 \le w_{it} \le 1.25`$: opening of the valve (`opening`)
- $`F_{it}`$: flow through the valve (`flow`)
- $`\Delta_{it} \ge 0`$: level difference at the valve (`drop`)
- $`7.2 \le h_t \le 10.8`$: length of the step in seconds, which is 9 with a change of at most 20% (`length`)
- $`b_{it} \in \{0, 1\}`$: 1 if the water is above the inlet of the tank during the step (`high`)

**Model**

```math
\begin{aligned}
\min \quad & \sum_{i \in I} \sum_{t \ge 1} h_t (L_{it} - L^*)^2 \\
\text{s.t.} \quad & A (L_{it} - L_{i,t-1}) = h_t (F_{i-1,t} - F_{it}) && \forall i \in I,\ t \ge 1 \\
& F_{0t} = k w_{0t} && \forall t \ge 1 \\
& F_{it} = k w_{it} \sqrt{\Delta_{it}} && \forall i \in I,\ t \ge 1 \\
& \Delta_{it} = L_{it} - (L_{i+1,t} - H) b_{i+1,t} && \forall i \in \{1, 2\},\ t \ge 1 \\
& \Delta_{3t} = L_{3t} && \forall t \ge 1 \\
& b_{it} - 1 \le L_{it} - H \le b_{it} && \forall i \in \{2, 3\},\ t \ge 1 \\
& b_{it} - 1 \le L_{i,t-1} - H \le b_{it} && \forall i \in \{2, 3\},\ t \ge 1 \\
& \sum_{t \ge 1} h_t = 180 \\
& L_{i0} = 0.1,\ L_{i,20} = L^* && \forall i \in I
\end{aligned}
```

The constraints say, in order:

1. The level changes with the flows into and out of the tank.
2. The flow into the first tank only depends on its valve.
3. The flow out of a tank also grows with the square root of the level difference.
4. If the water in the next tank is above its inlet, it pushes back.
5. Behind the last tank, nothing pushes back.
6. This connects the binary variable with the level at the end of the step.
7. This is the same for the level at the start of the step. So the water only crosses the inlet between two steps.
8. All steps together take 180 seconds.
9. The levels at the start and at the end are given.

## Run it

```bash
uv run python minlplib/cascading_tanks/gamspy_model.py
```

The model fits the demo license. All numbers are in the model, so there is no `instances.csv` and no data loader.

## Results

SBB, GAMSPy's default solver for this model, found this solution. The model is not convex, so SBB can't prove that it is the best. But MINLPLib lists a lower bound that is nearly equal to the value.

| Instance | Variables | Constraints | Objective | Reference value | Type |
|---|---|---|---|---|---|
| `casctanks` | 343 | 361 | 9.16348 | 9.16348 [1] | Published |

All tanks have the wanted level after four steps, which is less than 40 seconds.

## Source

- **Problem and data:** Gopalakrishnan and Biegler [2]. The numbers are from their file `Tank_MINLP2.gms`. All files on minlp.org have the license [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), as its [instructions](https://www.minlp.org/goals/instructions.php) say. The model is written from the problem definition.
- **Difference to the text:** in the text of the source, the model on the grid has the two limits of constraints 6 and 7 the wrong way round. The file and our model have them as above.

References:

1. MINLPLib, instance [`casctanks`](https://www.minlplib.org/casctanks.html).
2. A. Gopalakrishnan and L. T. Biegler, "MINLP and MPCC formulations for the cascading tanks problem", [minlp.org, problem 140](https://www.minlp.org/library/problem/index.php?i=140) (2011).
