---
created: 2026-12-08
tags: [resource, computer-science, complexity-theory, algorithms]
status: reference
---

# Computer Science - P vs NP

If a solution can be **verified** efficiently, can it also be **found** efficiently? P vs NP formalises that question for decision problems (yes/no answers). It is open, and it is a Millennium Prize Problem worth USD 1 million.

Related: [[Computer Science]] · [[Computer Science - RSA-2048]] · [[SAT]] · [[Polynomial-Time Reduction]]

## The classes

| Class | Meaning | Example |
|---|---|---|
| P | Solvable in deterministic polynomial time | Does an array contain a given value? |
| NP | Yes-instances have polynomial-size certificates checkable in polynomial time | Does a Boolean formula have a satisfying assignment? |
| NP-hard | At least as hard as every problem in NP under polynomial-time reductions | Travelling Salesman optimisation |
| NP-complete | NP-hard **and** in NP | SAT, 3-SAT, Subset Sum (decision) |

- NP means **nondeterministic polynomial time**, not "non-polynomial".
- Every problem in P is also in NP.
- Polynomial time means O(n^k) for a fixed k, where n is the encoded input length. Polynomial does not mean fast in practice.

## Finding versus verifying

Subset Sum:

```python
numbers = [3, 7, 12, 19, 25, 31]
target = 44
```

A certificate is `[7, 12, 25]`. Checking it is cheap: confirm each element is in the input and the sum is 44. Finding it may take far more work.

Generalised Sudoku works the same way: checking a filled grid is easy, finding the fill may not be. The NP-complete problem is the generalised n×n version, not the fixed 9×9 puzzle.

## Why input size matters

| n | n³ | 2^n |
|---:|---:|---:|
| 10 | 1,000 | 1,024 |
| 20 | 8,000 | 1,048,576 |
| 50 | 125,000 | 1,125,899,906,842,624 |
| 100 | 1,000,000 | ≈ 1.27 × 10^30 |

Illustrative operation counts, not measured runtimes. Exponential growth eventually beats any fixed polynomial.

- Brute-force Subset Sum checks 2^m subsets for m elements.
- Dynamic programming runs in O(mT) for target T. T can be exponential in its binary length, so this is **pseudo-polynomial**, not evidence that P = NP.

## Proving P = NP

One sufficient route: a deterministic polynomial-time algorithm for **any** NP-complete problem, with proofs of its correctness and running time.

```mermaid
flowchart TD
    A[Any problem in NP] -->|Polynomial-time reduction| B[SAT instance]
    B --> C[Hypothetical polynomial-time SAT solver]
    C --> D[Correct yes/no answer]
    D --> E[Every NP problem is in P]
    E --> F[P = NP]
```

A reduction converts one problem's instance into another's while preserving the answer. Every NP problem reduces to SAT (Cook, 1971), so a fast SAT solver solves all of NP.

A constructive proof must establish:

1. **Correctness**: answers yes exactly when a solution exists.
2. **Generality**: works on every valid input, not just benchmarks.
3. **Termination**: always finishes.
4. **Complexity**: worst case bounded by a fixed polynomial in the encoded input length.

A nonconstructive proof would also count. Working code is not logically required.

**Proof outline (hypothetical):** a SAT algorithm is proven to take at most Cn³ steps. Any language L in NP reduces to SAT in polynomial time. Composing the reduction with the solver decides L in polynomial time, so NP ⊆ P. P ⊆ NP already holds, so P = NP.

## Proving P ≠ NP

Show that at least one NP language has **no** deterministic polynomial-time algorithm, for example a superpolynomial lower bound for SAT on the standard model.

The proof must rule out every algorithm, including ones nobody has invented. None of these count:

- brute force being slow
- a particular solver failing
- millions of experiments taking exponential time

## Known proof barriers

| Barrier | Main idea |
|---|---|
| Relativization (1975) | Oracle worlds exist where P = NP and others where P ≠ NP, so purely relativizing arguments cannot settle it. |
| Natural proofs (1990s) | Under strong pseudorandomness assumptions, a broad class of circuit lower-bound techniques cannot work. |
| Algebrization (2008) | Algebraic extensions of relativizing methods cannot settle it either. |

These rule out families of techniques, not every possible proof.

## Relationship to factoring and RSA

Factoring is a search problem. Its decision form asks whether N has a nontrivial divisor ≤ B. A divisor is easy to verify, and binary search over B with repeated division recovers the full factorisation from a decision oracle.

| Discovery | Implication |
|---|---|
| Practical attack on RSA-2048 | Does not prove P = NP |
| Polynomial-time classical factoring | Does not prove P = NP; factoring is not known to be NP-complete |
| P = NP | Polynomial-time factoring exists, though not necessarily practical |
| P ≠ NP | Does not guarantee RSA is secure; factoring could still be easy |

Decision factoring is in both NP and coNP, one reason it is not expected to be NP-complete.

Cryptographic side: [[Computer Science - RSA-2048]].

## If P = NP

- Scheduling, logistics, constraint solving, some automated theorem proving and much of cryptography would change.
- It would **not** solve undecidable problems or every scientific challenge.
- A polynomial algorithm can still have huge constants or exponents.

## Could AI solve it?

AI might find a new algorithm, lower-bound technique or proof. The result still needs rigorous checking; proof assistants such as Lean or Coq can verify a correctly formalised proof. Experimental success or an AI claim alone settles nothing: the universal statement must be proven.

## Sources

- Clay Mathematics Institute: https://www.claymath.org/millennium/p-vs-np/
- Stephen Cook (1971), *The Complexity of Theorem-Proving Procedures*.
- Richard Karp (1972), *Reducibility Among Combinatorial Problems*.
