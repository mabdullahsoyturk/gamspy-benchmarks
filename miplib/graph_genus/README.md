# Genus of a graph

Some graphs can't be drawn on a sphere without crossings. On a surface with more handles, such as a torus with one handle, more graphs can be drawn. Find the smallest number of handles that a graph needs. This number is its genus. The graph must be connected.

S. Beyer, M. Chimani, I. Hedtke and M. Kotrbčík wrote MIPs for this problem, and S. Beyer submitted some instances to MIPLIB [1, 2].

## Formulation

A drawing is described by the order of the neighbors around each vertex. This order also gives the faces: come to vertex $`v`$ from $`u`$, go on to the neighbor that follows $`u`$ in the order around $`v`$, and repeat this until the walk is back at its start. With Euler's formula, more faces mean fewer handles.

**Sets**

- $`V`$: vertices
- $`E`$: edges
- $`A`$: arcs, which are both directions of all edges
- $`F`$: faces. There are at most $`\lfloor 2 |E| / k \rfloor`$, and never more than the $`|E| - |V| + 2`$ faces on a sphere.
- $`T`$: turns $`(u, v, w)`$ with $`(u, v), (v, w) \in A`$ and $`u \ne w`$

**Parameters**

- $`k`$: number of edges in the shortest cycle of the graph (`shortest` in the code)
- $`d_v`$: number of neighbors (`degree`)
- $`l_v`$: any neighbor of $`v`$, which is the last one in the order around $`v`$ (`last`)

**Variables**

- $`g \ge 0`$, integer: genus (`genus`)
- $`y_f \in \{0, 1\}`$: 1 if the face exists (`used`)
- $`c_{uvf} \in \{0, 1\}`$: 1 if the arc is a side of the face (`side`)
- $`p_{uvw} \in \{0, 1\}`$: 1 if $`w`$ follows $`u`$ in the order around $`v`$ (`follows`)
- $`o_{vu} \in [0, d_v - 1]`$: place of $`u`$ in the order around $`v`$ (`place`)

**Model**

```math
\begin{aligned}
\min \quad & g \\
\text{s.t.} \quad & |V| - |E| + \sum_{f \in F} y_f = 2 - 2 g \\
& \sum_{f \in F} c_{uvf} = 1 && \forall (u, v) \in A \\
& \sum_{(u,v) \in A} c_{uvf} \ge k \, y_f && \forall f \\
& \sum_{u : (u,v) \in A} c_{uvf} = \sum_{w : (v,w) \in A} c_{vwf} && \forall v, f \\
& \sum_{w : (u,v,w) \in T} p_{uvw} = 1 && \forall (u, v) \in A \\
& \sum_{u : (u,v,w) \in T} p_{uvw} = 1 && \forall (v, w) \in A \\
& c_{vwf} \ge c_{uvf} + p_{uvw} - 1 && \forall (u, v, w) \in T, f \\
& c_{uvf} \ge c_{vwf} + p_{uvw} - 1 && \forall (u, v, w) \in T, f \\
& o_{vw} \ge o_{vu} + 1 - d_v (1 - p_{uvw}) && \forall (u, v, w) \in T : u \ne l_v \\
& y_f \le y_{f-1} && \forall f > 1
\end{aligned}
```

The constraints say, in order:

1. Euler's formula connects the faces and the genus.
2. Each arc is a side of one face.
3. A face has at least as many sides as the shortest cycle.
4. A face is closed: it enters and leaves a vertex equally often.
5. Around $`v`$, one neighbor follows $`u`$.
6. Around $`v`$, one neighbor is ahead of $`w`$.
7. If $`w`$ follows $`u`$, the face of $`(u, v)`$ goes on with $`(v, w)`$.
8. The other way around, the face of $`(v, w)`$ comes from $`(u, v)`$.
9. All neighbors of a vertex are in one circle, because only the last one can be followed by an earlier one.
10. The first faces are used, to avoid equal solutions.

The seventh constraint follows from the eighth one, and the other way around, because each arc has only one face.

**Smaller graphs**

The loader removes vertices with one edge, because they can be drawn anywhere. It replaces a vertex with two edges by an edge between its neighbors. This doesn't change the genus.

## Run it

```bash
uv run python miplib/graph_genus/gamspy_model.py               # k5
uv run python miplib/graph_genus/gamspy_model.py petersen
uv run python miplib/graph_genus/gamspy_model.py g.31.8
```

`k5` is the complete graph with five vertices, and `k3-3` has two groups of three vertices and all edges between the groups. Other numbers work in the same way. If the loader removes all vertices, as for `k3`, the genus is 0. The first four instances in the table fit the demo license, and the code downloads the last two when they are first used.

## Results

CPLEX proved the first five results. It had a time limit of 20 minutes for the last two.

| Graph | Vertices | Edges | Variables | Constraints | Genus | Lower bound | Reference value | Type |
|---|---|---|---|---|---|---|---|---|
| `k5` | 5 | 10 | 207 | 867 | 1 | 1 | 1 [3] | Published |
| `k3-3` | 6 | 9 | 131 | 398 | 1 | 1 | 1 [4] | Published |
| `petersen` | 10 | 15 | 277 | 922 | 1 | 1 | 1 | Computed |
| `k4-4` | 8 | 16 | 393 | 1,784 | 1 | 1 | 1 [4] | Published |
| `k7` | 7 | 21 | 855 | 6,307 | 1 | 1 | 1 [3] | Published |
| `g.31.8` | 31 | 58 | 3,928 | 25,882 | 9 | 0 | 3 [1] | Published |
| `grafo5708.48` | 30 | 57 | 3,802 | 21,954 | - | 0 | 4 [1] | Published |

The value of `petersen` comes from trying all orders of the neighbors, which is in the test. The sizes of the last two graphs are the ones after the loader made them smaller. MIPLIB calls them `genus-g31-8` and `genus-sym-grafo5708-48`, and lists both as open. It has the number of faces as a negative number: the best known values are 23 and 21 faces, which means a genus of 3 and 4. The model here is far from these values in our time limit. It found no solution at all for `grafo5708.48`.

## Source

- **Problem:** Beyer, Chimani, Hedtke and Kotrbčík [2].
- **Data:** `g.31.8` is from the AT&T graphs and `grafo5708.48` from the Rome graphs. Both collections are on the [page of the Graph Drawing symposium](https://graphdrawing.unipg.it/data.html), which states no license. So the files are not in this folder, and [instances.csv](instances.csv) has their links.

References:

1. MIPLIB 2017, instances [`genus-g31-8`](https://miplib.zib.de/instance_details_genus-g31-8.html) and [`genus-sym-grafo5708-48`](https://miplib.zib.de/instance_details_genus-sym-grafo5708-48.html).
2. S. Beyer, M. Chimani, I. Hedtke, and M. Kotrbčík, "A Practical Method for the Minimum Genus of a Graph: Models and Experiments", *Experimental Algorithms (SEA 2016)*, Lecture Notes in Computer Science, vol. 9685, pp. 75-88, 2016.
3. G. Ringel and J. W. T. Youngs, "Solution of the Heawood map-coloring problem", *Proceedings of the National Academy of Sciences*, vol. 60, no. 2, pp. 438-445, 1968.
4. G. Ringel, "Das Geschlecht des vollständigen paaren Graphen", *Abhandlungen aus dem Mathematischen Seminar der Universität Hamburg*, vol. 28, pp. 139-150, 1965.
