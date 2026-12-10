# 0/1 Knapsack Blitz — Fastest Solver

[![make.fun](https://img.shields.io/badge/make.fun-bounty-blue)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in Python 3.13 (standard library only),
built for the make.fun bounty above.

## Run

The program reads the single input file in `/input` (or
`$MAKEFUN_INPUT_DIR`) and writes answers to `/output/<stem>.out`
(or `$MAKEFUN_OUTPUT_DIR`):

```sh
python3 main.py
```

Input: `T`, then per case `N W` followed by `N` lines of
`weight value`. Output: one exact optimal value per case.

## How it works

Each case meets at least one of four bounds (small `n * W`, small
`n * total value`, `n <= 30`, or everything fits), so the solver
picks the cheapest exact method per case:

- **Everything fits** — answer is the sum of values.
- **DP over capacities / DP over values** — the whole DP row is
  packed into lanes of one Python big integer. Adding an item is a
  shift plus a parallel add, and the element-wise max/min uses a
  guard-bit subtraction trick, so each row update runs in C bigint
  code instead of a Python loop over cells.
- **Few items, huge weights/values** — a Pareto frontier of
  nondominated (weight, value) pairs, with meet-in-the-middle
  (subset enumeration encoded as single ints, frontier pruning,
  two-pointer sweep) when the frontier would explode, e.g. for
  near-equal value densities.
- With a small capacity and very many items, only the most valuable
  `floor(W / w)` items of each weight `w` are kept — the rest can
  never be taken together.

The solver is deterministic: identical input always produces
byte-identical output.
