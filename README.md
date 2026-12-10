# makefun-knapsack-blitz

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reyhanajasi/makefun-knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reyhanajasi/makefun-knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in Python 3.13 (standard library only), built for the make.fun bounty above. Each case meets at least one of four bounds (small `n * W`, small `n * total value`, `n <= 30`, or everything fits), so the solver picks the cheapest exact method per case: packed-lane DP over capacities/values (the whole DP row packed into lanes of one Python big integer, updated with shift + parallel add and a guard-bit max/min trick), a Pareto frontier of nondominated (weight, value) pairs with meet-in-the-middle when the frontier would explode, and a per-weight reduction keeping only the most valuable `floor(W / w)` items of each weight `w` when capacity is small and items are many. The solver is deterministic: identical input always produces byte-identical output.

## Run it

```sh
python3 main.py
```

Reads the single input file in `/input` (or `$MAKEFUN_INPUT_DIR`) and writes answers to `/output/<stem>.out` (or `$MAKEFUN_OUTPUT_DIR`). Input: `T`, then per case `N W` followed by `N` lines of `weight value`. Output: one exact optimal value per case.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
