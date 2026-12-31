# Differential attack on AES: patterns of active bytes

AES encrypts a block of 16 bytes in several rounds, with a key of 16, 24 or 32 bytes (the model covers the first two). A differential attack encrypts two texts with two keys that differ in a known way, and follows how the difference spreads through the rounds. A byte is *active* if it differs between the two encryptions. Each active byte that goes through the S-box of AES makes the attack less likely to work, so good attacks have few of them.

The first step of such an attack only decides which bytes are active, not by how much they differ. Decide for each round which bytes of the state and of the round key are active, so that the rules of AES allow this pattern, and so that exactly a given number of bytes go through an S-box with a difference.

D. Gerault, M. Minier and C. Solnon wrote this model for constraint programming [1]. The MiniZinc version [2] became the instances `cryptanalysiskb128n5obj*` of MIPLIB 2017 [3, 4]. A pattern that this model allows can still be impossible for real byte values. The second step of the attack, which checks this and computes the probability, is not part of the problem.

## Formulation

**Sets and numbering**

- Columns $`x = 0, \ldots, 4n - 1`$ for $`n`$ rounds: column $`x`$ is column $`x \bmod 4`$ of round $`\lfloor x/4 \rfloor`$ (`c`). The round key has a column with the same number.
- Rows $`i = 0, \ldots, 3`$ (`i`)
- The key schedule makes the key columns one by one. Column $`x \ge \kappa`$ comes from the columns $`a = x - \kappa`$ (`back`) and $`b = x - 1`$ (`left`), where $`\kappa`$ is the number of columns of the key (4 for AES-128, 6 for AES-192). If $`x`$ is a multiple of $`\kappa`$, column $`b`$ goes through RotWord and SubBytes first (`rotated`), and otherwise not (`plain`).
- Components $`k`$ (`k`): the key bytes are XOR sums of components. There is one component for each byte of the first key, and one for the result of SubBytes in a rotated column. See the note below.

**Parameters**

- $`n`$: rounds, $`\kappa`$: columns of the key
- $`T`$: active bytes of the pattern (`target`)

**Variables** (binary, except $`Q`$ and $`R`$)

- $`X_{xi}`$: state byte after AddRoundKey (`state`)
- $`S_{xi}`$: state byte after SubBytes and ShiftRows (`shifted`)
- $`Y_{xi}`$: state byte after MixColumns, for the rounds before the last (`mixed`)
- $`K_{xi}`$: byte of the round key (`key`)
- $`C_{xik}`$: 1 if component $`k`$ is part of the key byte (`part`)
- $`E_{xyi}`$, for $`x < y`$: 1 if the key bytes in row $`i`$ of columns $`x`$ and $`y`$ have the same difference (`same`)
- Helpers for the rules below: $`M_x`$ (`mds`), $`W_{xi}`$ (`several`), $`D_{xyik}`$ (`differs`), $`A_{xik}`$ and $`L_{xik}`$ (`with_back`, `with_left`), $`B_{xy}`$ (`before_sb`), $`Q_{xyi}`$ and $`R_{xyi}`$ (`equal_shifted`, `equal_mixed`, between 0 and 1)

**XOR of bytes.** If $`c = a \oplus b`$, then $`a + b + c \ne 1`$: a difference can't come from nowhere. Two active bytes can cancel each other, so $`a = b = 1`$ allows $`c = 0`$ and $`c = 1`$. The model writes this rule as three inequalities $`a \le b + c`$, $`b \le a + c`$ and $`c \le a + b`$.

**Model**

```math
\begin{aligned}
& \sum_{x,i} S_{xi} + \sum_{x \equiv \kappa - 1 \;(\mathrm{mod}\ \kappa)} \sum_i K_{xi} = T \\
& Y_{x-4,i} + K_{xi} + X_{xi} \ne 1 && \forall x \ge 4, i \\
& S_{xi} = X_{x - (x \bmod 4) + ((x + i) \bmod 4),\, i} && \forall x, i \\
& \sum_i (S_{xi} + Y_{xi}) \ge 5 M_x, \quad S_{xi} \le M_x, \quad Y_{xi} \le M_x && \forall x < 4(n - 1), i
\end{aligned}
```

The first constraint counts the bytes that go through an S-box: all bytes of the state, and the key bytes of the columns that go through SubBytes in the key schedule. The others are AddRoundKey, ShiftRows and MixColumns. MixColumns is an MDS matrix: a column with a difference has at least 5 active bytes before and after it together.

**Key schedule**, for each column $`x \ge \kappa`$ with $`a = x - \kappa`$ and $`b = x - 1`$, and each row $`i`$:

```math
\begin{aligned}
& K_{ai} + K_{b,i+1} + K_{xi} \ne 1, \quad C_{xik} = \begin{cases} K_{b,i+1} & \text{for the new component of } x \\ C_{aik} & \text{otherwise} \end{cases} && \text{if } x \text{ is rotated} \\
& K_{ai} + K_{bi} + K_{xi} \ne 1, \quad E_{abi} = 1 - K_{xi}, \quad E_{axi} = 1 - K_{bi}, \quad E_{bxi} = 1 - K_{ai} && \text{if } x \text{ is plain} \\
& C_{xik} = C_{aik} K_{ai} \oplus C_{bik} K_{bi} && \text{if } x \text{ is plain} \\
& \sum_k C_{xik} + K_{xi} \ne 1
\end{aligned}
```

Row $`i + 1`$ is taken modulo 4 (RotWord). In a plain column, if one of the three bytes has no difference, the other two are equal. The products and the XOR of binaries are written with the usual linear inequalities, through $`A`$ and $`L`$. The last line says: a byte with one component has a difference, and a byte without components has none. A helper $`W_{xi}`$ writes it as $`2 W_{xi} \le \sum_k C_{xik} + K_{xi}`$, with $`C_{xik} \le W_{xi}`$ and $`K_{xi} \le W_{xi}`$. For the first $`\kappa`$ columns, $`C_{xik} = K_{xi}`$ for the component of the byte, and 0 for all others.

**Equal key bytes**, for each pair $`x < y`$ and row $`i`$:

```math
\begin{aligned}
& E_{xyi} = 1 \Rightarrow K_{xi} = K_{yi}, \qquad K_{xi} + K_{yi} + E_{xyi} \ge 1 \\
& \sum_k D_{xyik} \ge 1 - E_{xyi}, \quad D_{xyik} \le C_{xik} + C_{yik}, \quad D_{xyik} \le 2 - C_{xik} - C_{yik} \\
& E_{xyi} + E_{xzi} + E_{yzi} \ne 2 && \text{for } x < y < z
\end{aligned}
```

Equal bytes have the same pattern, two bytes without a difference are equal, bytes with the same components are equal (if $`E = 0`$, some $`D`$ must show a different component), and equality is transitive. The last rule is written as three inequalities such as $`E_{xyi} + E_{xzi} - E_{yzi} \le 1`$.

**MixColumns of two columns**, for each pair $`4 \le x < y`$: if the two columns $`x - 4`$ and $`y - 4`$ differ before SubBytes ($`B_{xy} = 1`$), then MixColumns of their XOR is also an MDS transform:

```math
\sum_i (Q_{xyi} + R_{xyi}) \le 3 + 5 (1 - B_{xy})
```

$`Q_{xyi} \ge 1 - S_{x-4,i} - S_{y-4,i}`$ counts rows where both columns are inactive after ShiftRows. $`R_{xyi}`$ counts rows that are equal after MixColumns: both inactive ($`R \ge 1 - Y_{x-4,i} - Y_{y-4,i}`$), or both inactive after AddRoundKey with equal key bytes ($`R \ge E_{xyi} - X_{xi} - X_{yi}`$). $`B_{xy}`$ must be 1 if a row shows a difference: $`S`$ or $`Y`$ of the two columns differ, both columns are inactive after AddRoundKey with different key bytes, or the key bytes are equal and active but the states after AddRoundKey differ.

## Run it

```bash
uv run python miplib/aes_differential_attack/gamspy_model.py                   # fewest active bytes, 4 rounds
uv run python miplib/aes_differential_attack/gamspy_model.py kb128_n5_obj16    # an instance
```

Without an argument, the program finds the fewest active bytes for 4 rounds of AES-128. To do this, the model drops the target and minimizes the number of active bytes, with at least one. With the name of an instance, it looks for a pattern with the target. The name has the key length, the number of rounds and the target. Both need a full license. The program prints the pattern of active bytes, or that there is none.

## Results

| Instance | Result | Reference | Variables | Constraints | Solver | Status |
|---|---|---|---:|---:|---|---|
| 3 rounds, AES-128, fewest active bytes | 5 | 5 (published) [1] | 3,253 | 10,965 | CPLEX | Optimal |
| 4 rounds, AES-128, fewest active bytes | 12 | 12 (published) [1] | 6,303 | 23,067 | CPLEX | Optimal |
| 3 rounds, AES-192, fewest active bytes | 1 | 1 (proven) | 3,541 | 11,313 | CPLEX | Optimal |
| `kb128_n5_obj11` | no pattern | no pattern (published) [1] | 10,649 | 41,257 | CPLEX | Infeasible |
| `kb128_n5_obj14` | no pattern | no pattern (published) [4] | 10,649 | 41,257 | CPLEX | Infeasible |
| `kb128_n5_obj16` | a pattern | a pattern exists (published) [3] | 10,649 | 41,257 | CPLEX | Feasible |
| `kb128_n5_obj17` | a pattern | a pattern exists (published) [1] | 10,649 | 41,257 | CPLEX | Feasible |

The references for 3 and 4 rounds are from Table 1 of [1]: the model there (their "Model 2", the one of the MiniZinc file) has no solution with 4 and 11 active bytes, and solutions with 5 and 12. For AES-192, the value 1 is our own result: the model needs at least one active byte, and CPLEX finds a pattern with one. The tests also check each solution with the rules of the MiniZinc model, written in plain Python.

The instances of MIPLIB have 48,950 variables and 98,021 constraints. They are larger, probably because MiniZinc makes helper variables for tests such as $`a + b + c \ne 1`$. For 5 rounds, [1] reports 35 patterns with 16 active bytes and none with 14, as MIPLIB does. It also has none with 11, and 50 with 17. Our model agrees (see below). We don't know of a result for `kb192_n7_obj10`.

For the four instances with 5 rounds, CPLEX had a time limit of 30 minutes and 6 threads. It found a pattern for `kb128_n5_obj16` and `kb128_n5_obj17`, and proved that `kb128_n5_obj11` and `kb128_n5_obj14` have none. Both patterns also pass the check of the tests. The tests don't solve these instances, because they take more than 10 minutes.

## Source

- **Problem:** the paper [1] and its MiniZinc model `step1_aes.mzn` [2]. Our model has the same rules, written as linear constraints. We left out the variables that only count the active bytes of a column, and the symmetric half of the equal key bytes.
- **Components of the key:** the MiniZinc model numbers the new component of a rotated column $`x`$ as $`4 \lfloor x/\kappa \rfloor + (x \bmod 4)`$. For later columns, this number is beyond the last component, so the model makes no new component there and keeps those of column $`x - \kappa`$. For 5 rounds of AES-128, this happens in columns 12 and 16. We do the same, so that the instances are the ones of MIPLIB.
- **Data:** the five instances of the MiniZinc benchmarks [2], [MIT license](DATA_LICENSE). Each one has only three numbers, which are in [data](data).

References:

1. D. Gerault, M. Minier and C. Solnon, "Constraint programming models for chosen key differential cryptanalysis", in *Principles and Practice of Constraint Programming (CP 2016)*, LNCS 9892, Springer (2016), pp. 584-601. [HAL](https://hal.science/hal-01331222)
2. MiniZinc benchmarks, [`problems/cryptanalysis`](https://github.com/MiniZinc/minizinc-benchmarks/tree/main/problems/cryptanalysis).
3. MIPLIB 2017, instance [`cryptanalysiskb128n5obj16`](https://miplib.zib.de/instance_details_cryptanalysiskb128n5obj16.html).
4. MIPLIB 2017, instance [`cryptanalysiskb128n5obj14`](https://miplib.zib.de/instance_details_cryptanalysiskb128n5obj14.html).
