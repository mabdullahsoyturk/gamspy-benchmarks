# Source data for MIPLIB problems

The MIPLIB 2017 collection has 1,065 instances. Most of them are flat files without the original sets and tables, so we can only use a problem if its source data is public somewhere else. See [ADR 0001](../adr/0001-build-only-from-source-data.md).

We looked for the source of every group of instances in December 2026:

- **49 problems have public source data**, or need no data beyond a few numbers. They are in the table below, and each one has a ticket and a row in the README.
- **20 problems are doubtful.** Their data is incomplete, or they are close to a problem that we already have. We don't add them for now.
- **About 860 instances are rejected**, because we found no public data or the problem is already in the README.

One problem can have many instances.

## How to read the table

- **Values** are from MIPLIB, with its status in parentheses. *Easy* means solved within an hour with a common solver, *hard* means solved with more effort, and *open* means that the best known value is not proven to be optimal.
- **Data** links to the source.
- Nothing here was modeled or solved yet. Check the value again when you build a model, because the instance may differ a little from the source. Where the note asks for a smaller instance, it needs its own reference value.
- The files in MIPLIB that come from the MiniZinc benchmarks are automatic translations of constraint programs. A model written by hand has other variables and another size. We matched their data files by name and did not open each one.

## Licenses

| Source | License of the data |
|---|---|
| [MiniZinc benchmarks](https://github.com/MiniZinc/minizinc-benchmarks) | MIT |
| [SLIM data](https://github.com/ustunb/miplib2017-slim) | BSD-3-Clause |
| Problems that need no data | Not needed |
| Other sources | Not stated, unless the note says otherwise |

If the license doesn't allow sharing the data, or isn't stated, the ticket has to settle how to use it before a file is added to the repo.

## Problems with source data

| Problem | Values in MIPLIB | Data | Note |
|---|---|---|---|
| **EnLight puzzle.** Switch lamps on a board, each together with its neighbors, so that all lamps are off after the fewest moves. | `enlight8`: 27 (easy)<br>`enlight_hard`: 37 (easy) | [MIPLIB 2003 contributions](https://miplib2010.zib.de/contrib/miplib2003-contrib/AdrianZymolka/) | `enlight4`, `enlight9` and `enlight11` have no solution. |
| **Watch schedule for a sailing crew.** Assign 8 sailors to 28 watches of two or three people so that everybody works equally often, as often as possible, has breaks and shares a watch with everybody. | `wachplan`: -8 (easy) | [MIPLIB 2010 submissions](https://miplib2010.zib.de/contrib/submission2010/sebastian_orlowski/) | The only definition is the commented model. |
| **Squaring the square.** Cut an n by n square into the fewest smaller squares with whole-number sides. | `square23`: 13 (easy)<br>`square31`: 15 (easy) | [arXiv](https://arxiv.org/abs/1401.6387) | The data is only the side of the square. |
| **Queens that attack at most one other queen.** Place as many queens as possible on a board so that each attacks at most one other. | `queens-30`: -40 (hard) | [IBM Ponder This](https://research.ibm.com/haifa/ponderthis/solutions/August2008.html) | The page gives 10 queens for an 8 by 8 board, which is a good small instance. |
| **Two copies of each letter at a fixed distance.** Place two copies of 26 letters in a string so that exactly k characters stand between the two copies of letter k. | `ponderthis0517-inf`: no solution (easy) | [IBM Ponder This](https://research.ibm.com/haifa/ponderthis/solutions/May2017.html) | The instance has no solution with 52 positions. With 53, there is one. |
| **Two-coloring of Pythagorean triples.** Color the numbers 1 to 7824 with two colors so that no Pythagorean triple has one color. | `pythago7824`: 0 (easy) | [MIPLIB](https://miplib.zib.de/instance_details_pythago7824.html) | A smaller limit than 7,824 is much easier. |
| **Peg solitaire.** Choose jumps so that only one peg stays on the board. | `peg-solitaire-a3`: 1 (easy) | [MIPLIB models](https://miplib.zib.de/downloads/models.zip) | The source is an AMPL model without data. It uses the board with 37 holes, not the more common one with 33. The start hole `a3` must be read as a position. |
| **Packing cubes into the smallest box.** Place cubes of side 1 to 5 in a box whose sum of sides is smallest. | `neos-5149806-wieprz`: 21 (easy) | [MIPLIB models](https://miplib.zib.de/downloads/models.zip) | The sizes of the cubes are the only data. |
| **Golomb ruler.** Place 9 marks on the shortest ruler so that all distances between marks are different. | `ghoulomb4-9-10i`: 44 (easy) | [MiniZinc benchmarks `ghoulomb`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/ghoulomb) | The data is only the number of marks. The source also builds two other rulers, with 4 and 10 marks, which do not affect the value. Leave them out. |
| **Fast matrix multiplication.** Find a way to multiply two small matrices with a given number of multiplications and few additions. | `fastxgemm-n2r7s4t1`: 42 (easy)<br>`fastxgemm-n2r6s0t2`: 230 (easy) | [L. Sorber](https://github.com/lsorber/fast-matrix-multiplication) | The data is only the sizes and penalties. Seven products for 2 by 2 matrices is the method of Strassen. |
| **Maximum independent set in code graphs.** Choose as many vertices of a graph as possible with no edge between them. | `sorrell3`: -16 (easy)<br>`sorrell8`: -350 (easy)<br>`sorrell4`: -24 (hard)<br>`cod105`: -12 (easy) | [OEIS](https://oeis.org/A265032/a265032.html) | `cod105` asks for the largest binary code with words of length 10 and distance 5, which is the same problem. We only recognized it by its size and value. `sorrell8` is the graph `1tc.2048` without two isolated vertices, so the whole graph has a value of 352. There are smaller graphs on the page. |
| **Treewidth of a graph.** Order the vertices of a graph so that the largest bag of the tree decomposition is as small as possible. | `tw-myciel4`: 10 (hard) | [DIMACS graphs](https://mat.tepper.cmu.edu/COLOR/instances/myciel4.col) | Hard. Use the smaller graph `myciel3`. |
| **Pathwidth of a graph.** Order the vertices of a graph so that the largest bag of the path decomposition is as small as possible. | `pw-myciel4`: 10 (easy) | [DIMACS graphs](https://mat.tepper.cmu.edu/COLOR/instances/myciel4.col) | Same graph as for treewidth. |
| **Genus of a graph.** Find the simplest surface on which a graph can be drawn without crossings. | `genus-g31-8`: -23 (open)<br>`genus-sym-grafo5708-48`: -21 (open) | [Graph Drawing data](https://graphdrawing.unipg.it/data.html) | Open. The value is the negative number of faces, which gives the genus. The graphs are `g.31.8` in `north-graphml.tgz` and `grafo5708.48` in `rome-graphml.tgz`. Small complete graphs have a known genus and are good small instances. The instance of `grafo5708.48` is a simplified graph with fewer edges but the same number of faces. |
| **Cumulative scheduling.** Choose start times for 50 jobs so that a shared capacity is never exceeded and the makespan or the weighted delay is smallest. | `csched008`: 173 (easy)<br>`csched007`: 351 (easy)<br>`csched010`: 408 (easy) | [CuSPLIB](http://moya.bus.miami.edu/~tallys/cusplib/) | `csched008` minimizes the makespan, and the others the weighted delay. |
| **Flexible job shop scheduling.** Choose a machine and a start time for each operation so that all jobs end as early as possible. | `fjspeasy01i`: 253 (easy) | [MiniZinc benchmarks `fjsp`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/fjsp) | Each operation can use several machines, unlike in the job shop problem in the README. |
| **Multi-skilled project scheduling.** Schedule activities and assign workers with the right skills so that the project ends as early as possible. | `mspsphard01i`: 35 (easy)<br>`mspsphard03i`: 30 (easy) | [MiniZinc benchmarks `mspsp`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/mspsp) | Workers have skills, unlike in the project scheduling problems in the README. |
| **Assigning people to balanced groups.** Assign people to groups of nearly equal size so that members of a group have as little in common as possible. | `assign1-5-8`: 212 (easy)<br>`assign1-10-4`: 422 (open) | [MIPLIB 2010 submissions](https://miplib2010.zib.de/contrib/submission2010/Robert_Fourer/) | The groups differ by at most one person. The people are given by initials, which may be real. Replace them with numbers. |
| **Data-driven scoring systems.** Choose small whole-number points for each feature so that the resulting score separates two classes with few errors. | `breastcancer-regularized`: 35.7678 (easy)<br>`mushroom-best`: 0.0553338 (easy) | [SLIM data](https://github.com/ustunb/miplib2017-slim) | The data is from the UCI repository. |
| **Pattern set mining.** Choose one set of features that covers as many positive and as few negative examples as possible. | `hypothyroid-k1`: -2,851 (easy)<br>`splice1k1`: -394 (easy)<br>`k1mushroom`: -3,288 (easy) | [MiniZinc benchmarks `pattern-set-mining`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/pattern-set-mining) | |
| **Linear-to-program synthesis.** Choose the shortest sequence of simple arithmetic steps that computes a given linear function. | `l2p1i`: 6 (easy)<br>`l2p2i`: 8 (easy)<br>`l2p12`: 5 (easy) | [MiniZinc benchmarks `l2p`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/l2p) | |
| **Group, facility and day scheduling.** Assign items to groups, facilities and days before their deadlines at the smallest cost. | `gfd-schedulen25f5d20m10k3i`: 5 (easy)<br>`gfd-schedulen55f2d50m30k3i`: 6 (easy) | [MiniZinc benchmarks `gfd-schedule2`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/gfd-schedule2) | |
| **Decomposition of a radiation therapy matrix.** Split a matrix of radiation doses into simple beam shapes so that the beam-on time, then the number of shapes, is smallest. | `radiationm18-12-05`: 17,566 (easy)<br>`radiationm40-10-02`: 155,328 (easy) | [MiniZinc benchmarks `radiation`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/radiation) | The library also has smaller instances. |
| **Train rescheduling after a delay.** Choose new train times after a disruption so that the passengers arrive at the last station as early as possible. | `traininstance6`: 28,290 (easy)<br>`traininstance2`: 71,820 (easy) | [MiniZinc benchmarks `train`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/train) | |
| **Ship scheduling with tides and tugs.** Choose sailing times and tugs for ships in a tidal port so that the total cargo carried is largest. | `shipschedule3shipsi`: -265,650 (easy)<br>`shipschedule6shipsmixi`: -301,650 (easy) | [MiniZinc benchmarks `ship-schedule`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/ship-schedule) | |
| **Diameter-constrained minimum spanning tree.** Choose a cheapest spanning tree in which no path has more than 5 edges. | `diameterc-mstc-v20a190d5i`: 414 (easy)<br>`diameterc-msts-v40a100d5i`: 729 (easy) | [MiniZinc benchmarks `diameterc-mst`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/diameterc-mst) | |
| **Collecting the most gold within a fuel limit.** Choose a route through some of the houses that collects the most gold without using more fuel than allowed. | `mario-t-hard5i`: -4,482 (easy) | [MiniZinc benchmarks `mario`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/mario) | Also known as the orienteering problem. The library also has smaller instances. |
| **Free pizza vouchers.** Decide which pizzas to pay for and which to get free with vouchers so that the total paid is smallest. | `pizza27i`: 701,882 (open)<br>`pizza78i`: 564,039 (open) | [MiniZinc benchmarks `freepizza`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/freepizza) | The instances of MIPLIB are open. The library also has small ones, but their optimum must be computed. |
| **Handball league schedule.** Choose who plays whom, where and when in a Swedish handball league, with the fewest broken wishes about arenas and dates. | `elitserienhandball3i`: 4 (easy)<br>`elitserienhandball14i`: 2 (easy) | [MiniZinc benchmarks `elitserien`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/elitserien) | |
| **Rack configuration.** Place electronic modules on elements, frames and racks so that all technical rules hold. | `oocsp-racks030e6cci`: 0 (easy) | [MiniZinc benchmarks `oocsp_racks`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/oocsp_racks) | Any solution is optimal. |
| **Fillomino puzzle.** Fill a grid so that every number lies in a connected region of exactly that many cells. | `fillomino7x7-0i`: 0 (easy) | [MiniZinc benchmarks `fillomino`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/fillomino) | Any solution is optimal. |
| **Numberlink puzzle.** Connect equal numbers on a grid by paths that do not touch each other. | `amaze22012-06-28i`: 0 (easy)<br>`amaze22012-07-04i`: 0 (easy) | [MiniZinc benchmarks `amaze2`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/amaze2) | Any solution is optimal in MIPLIB. |
| **Differential attack on AES.** Decide which bytes of the text and the key carry a difference in each round of the AES cipher, for a fixed number of active bytes. | `cryptanalysiskb128n5obj16`: 0 (easy) | [MiniZinc benchmarks `cryptanalysis`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/cryptanalysis) | Any solution is optimal. The data is only the number of rounds, the key length and the target. |
| **Protein design.** Choose one conformation for each position of a protein so that the total energy is smallest. | `proteindesign121pgb11p9`: 1,209 (easy)<br>`proteindesign121hz512p9`: 1,473 (easy) | [MiniZinc benchmarks `proteindesign12`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/proteindesign12) | The instances have 130,000 to 160,000 variables. |
| **Optimal control of opinions.** Choose one public statement per round so that as many voters as possible end near the party position. | `rocI-3-11`: -50,403 (easy)<br>`rocII-5-11`: -6.6755 (easy) | [MIPLIB 2010 submissions](https://miplib2010.zib.de/contrib/submission2010/joerg_rambau/) | The author asks not to pass on the draft paper `roc.pdf`. Cite arXiv 1410.8419 instead. |
| **Minimum number of toll booths.** Choose the fewest roads to toll, and the tolls, so that selfish drivers use the roads in the way that is best for all. | `stockholm`: 120 (open) | [MIPLIB 2010 submissions](https://miplib2010.zib.de/contrib/submission2010/paul_rubin/) | `stockholm` is open. Sioux Falls, in the same folder, is easy and has an optimum of 32. |
| **Strengthening roads before an earthquake.** Choose which roads of Istanbul to strengthen within a budget so that the expected travel cost after an earthquake is smallest. | `istanbul-no-cutoff`: 204.082 (easy) | [Peeta et al.](https://engineering.purdue.edu/~peeta/data/disseminate/Disseminated-2010_COR_Disaster.pdf) | We did not check that the value belongs to these tables. The paper also has a small network with 9 links. |
| **Lot sizing with product families.** Choose when and how much to produce of each item when families of items share a setup. | `cmflsp40-24-10-7`: 51,664,409.27 (easy)<br>`cmflsp50-24-8-8`: 55,789,389.89 (easy) | [MIPLIB 2017 submissions](https://git.zib.de/miplib2017/submissions/-/tree/master/Andrea_Arias) | The lot sizing problem in the README has no families. A program can download the archive from the raw file link of the submission. The format is described in `models.zip`. |
| **Cash management for cash machines.** Choose the parameters of a cash delivery rule so that the predicted and real cash need of each machine differ as little as possible. | `atm20-100`: 2,463,621.58 (hard) | [DecompLib](https://github.com/tkralphs/DecompLib/tree/master/atm) | Hard. `coin-or/Dip` has a smaller instance. |
| **Bin packing with contiguity.** Cut items into strips of width 1 and place the strips of each item in neighboring columns so that the highest column is as low as possible. | `bppc8-09`: 472 (easy)<br>`bppc4-08`: 53 (easy) | [2DPackLib](https://site.unibo.it/operations-research/en/research/2dpacklib) | `bppc4-08` is `cl_04_020_08` in `CLASS.zip`. `bppc8-09` is `cl_08_020_09` without its two widest items, which leave no room beside them and add 53 to the height. |
| **Packing rectangles into the smallest square.** Place 33 rectangles, which may be turned, in the smallest square. | `liu`: 1,076 (open) | [MIPLIB models](https://miplib.zib.de/downloads/models.zip) | Open. Use only some of the rectangles for a small instance. |
| **Capacitated network design with link modules.** Choose capacity modules on the links of a telephone network and route all demands at the smallest cost. | `ta1-UUM`: 7,518,328.2 (easy)<br>`cost266-UUE`: 25,148,940.56 (easy) | [SNDlib](https://sndlib.put.poznan.pl/ta1.overview.action) | The page that explains the letters after the network name is gone, so the variant must be found by its value. |
| **Pipe routing in a plant.** Choose right-angled routes for pipes between boxes so that the cost of pipes and bends is smallest. | `piperout-03`: 74,982 (easy)<br>`piperout-d27`: 8,124 (easy) | [MIPLIB models](https://miplib.zib.de/downloads/models.zip) | The only definition is the commented model, which is long. |
| **Maritime inventory routing.** Route ships between loading and discharging ports so that no port runs empty or full and the cost is smallest. | `lr1dr02vc05v8a-t360`: 121,524.59 (open) | [MIRPLIB](https://mirplib.scl.gatech.edu/instances) | All feasible instances of MIPLIB are open. The library also has shorter horizons. |
| **Basketball season schedule.** Choose who plays whom, where and when for 9 college teams in 18 rounds. | `acc-tight5`: 0 (easy)<br>`acc-tight2`: 0 (easy) | [J. P. Walser](https://www.ps.uni-saarland.de/~walser/acc/model.html) | Any solution is optimal. The page says "All rights reserved", so check what may be used. Which rules belong to which instance must be found out. |
| **Timetable of a small college.** Give days, hours and rooms to all course sections so that no student group, teacher or room is needed twice. | `academictimetablesmall`: 0 (easy) | [MIPLIB models](https://miplib.zib.de/downloads/models.zip) | Any solution is optimal. |
| **Curriculum-based course timetabling.** Give periods and rooms to university lectures so that clashes are avoided and the penalty is smallest. | `comp07-2idx`: 6 (easy)<br>`comp08-2idx`: 37 (easy)<br>`comp21-2idx`: 74 (easy) | [MIPLIB models](https://miplib.zib.de/downloads/models.zip) | These instances assign periods but no rooms, so their values are not those of the ITC 2007 competition. The rules differ from timetabling in the README. |
| **High school timetabling.** Give times, teachers and rooms to all lessons of a school so that the penalty is smallest. | `brazil3`: 24 (easy)<br>`highschool1-aigio`: 0 (easy) | [XHSTT archive](https://www.utwente.nl/en/eemcs/dmmp/hstt/) | The format has many kinds of constraints. Use only those of the instance. |
| **Nurse rostering.** Assign shifts to nurses for four weeks so that all shifts are covered and the penalty for broken wishes is smallest. | `nursesched-sprint-late03`: 48 (easy)<br>`nursesched-sprint02`: 58 (easy)<br>`nursesched-medium04`: 237 (easy) | [INRC 2010](https://watt.cs.kuleuven.be/basic-page/first-international-nurse-rostering-competition) | The values of the first two agree with the results of the competition. Many kinds of soft constraints. |

## Doubtful problems

These have some public data, but we don't add them for now.

| Problem | Instances | Reason |
|---|---|---|
| Packing squares into a rectangle | `rpp22falsei` | Close to the packing problems in the README, and the extra rules of the model are not explained. |
| Mapping tasks to a network on a chip | `mappingmesh3x3mpeg2i` | The definition was corrected later, so the value may belong to a wrong one. |
| Stochastic vehicle routing | `stoch-vrpvrp-s5v2c8vrp-v2c8i` | The data is only inside a generated model. |
| Buying land for the red-cockaded woodpecker | `map16715-04`, `map14860-20` | The scenarios are random draws of a program, and the maps of the instances are missing. |
| Metro map layout of Tokyo | `tokyometro` | The exact model is in a thesis that we did not find, and the instance is open. |
| Maintenance schedule for hydropower units | `hgms-det`, `hgms30` | The description has no equations and no prices. |
| Assigning cars to dealers | `mad` | A good candidate, but the site of the data asked for a check that only a person can pass. |
| Largest group with distance at most two | `2club200v15p5scn` | The same site has the graph, so we could not open it. The instance is hard. |
| Fixed-charge transportation | `ran13x13`, `ran12x21` | We only found the data of another instance. The problem is a special case of network flow problems in the README. |
| Periodic timetabling | `timtab1`, `r4l4-02-tree-bounds-50` | The public instances are very large and unsolved. |
| Multi-level lot sizing with backlogging | `set3-10`, `set3-15` | The site of the data refuses automated access. |
| Traveling baseball fan | `tbfp-network` | The paper shows only the first rows of its tables. |
| Market split | `markshare_4_0`, `pb-market-split8-70-4` | The public instances are other random ones than those of MIPLIB. |
| Subspace codes | `cdc7-4-3-2` | No data is needed, but the instance is open and very symmetric. |
| Edge coloring of chained Petersen graphs | `chromaticindex32-8` | The exact graph is only in a paper that we did not open. |
| Container loading with identical cubes | `pigeon-08`, `pigeon-10` | A special case of container loading, which is in the README. |
| Adjusting tables to protect data | `osorio-cta`, `cbs-cta` | We found only flat files for these tables. |
| Ore trains on a line with passing loops | `loopha13` | The only definition is a GAMS model without comments on the rules. |
| Divisible binary codes | `8div-n59k10` | The instance has no solution and is hard to solve. |
| Steiner triple covering | `stein9inf`, `stein15inf` | A special case of set covering, which is in the README. The instances of MIPLIB were changed so that they have no solution. |

## Rejected

| Group | Instances | Reason |
|---|---|---|
| Same as a problem in the README | 61 | Multi-mode project scheduling, vehicle routing, p-median, Steiner trees, unit commitment, set partitioning, set covering and generalized assignment. |
| Old instances of MIPLIB | 75 | Such as `arki001`, `fiber`, `gt2` and `misc07`. The files are flat, and nothing names their data. `qap10` is a quadratic assignment problem, which is in the README, but we did not find its matrices. |
| NEOS submissions | 353 | `neos-*` and `ns*`. Nearly all submitters are anonymous. A few files have data, but no definition of the problem. |
| Models of companies, or with one submission each | 166 | Such as `50v-10`, `savsched1` and `supportcase*`. Neither the description nor the references name public data. |
| Mine production scheduling | 18 | The mines are private or random. The library MineLib has other mines, but we could not reach it. Check again later. |
| Train path allocation | 3 | `rail*`. The library TTPlib should have the data, but its site refused access. |
| Network design and lot sizing from papers | 51 | We found only flat files. |
| Logic and random instances | 13 | The source is a flat logic formula or random data. |
| Industrial projects without public data | 24 | `drayage*`, `fhnw-bin*`, `fhnw-schedule*`, `seqsolve1` and `shs*`. |
| Random data without the numbers | 5 | `control*`, `probportfolio` and `wnq*`. |
| Puzzles without public data | 3 | `datt256` and `fhnw-sq*`. |
| Incomplete data | 12 | `graphdraw*`, `minutedispatchstrategy`, `satellites*` and `v150d30-2hopcds`. |
| Other problems from papers | 72 | Such as `cvs*`, `gsvm*`, `polygonpack*` and `tanglegram*`. We found no source data. |
