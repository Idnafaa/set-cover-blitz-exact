# set-cover-blitz-exact

[![make.fun · u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![rank](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/Idnafaa/set-cover-blitz-exact/rank.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)
[![reward](https://make.fun/badge/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499/Idnafaa/set-cover-blitz-exact/reward.svg)](https://make.fun/bounty/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499)

Minimum subsets, exact, in pure Python — built for least CPU.
Each instance in the batch gets one line: the fewest subsets that
cover the universe, or -1 when cover is impossible.

Three layers. Below, a fractional packing bound from
water-filling dual ascent — element weights rise together until
a subset saturates and freezes its elements — run under three
rate profiles (uniform, degree-scaled, pseudo-random) keeping
the strongest weights; since no subset's weights sum past one,
the total bounds any cover from below. Above, a greedy cover
improved by iterated local search with larger ruin steps. Between
the bounds, a decision search for each k from the lower bound up:
branch on the scarcest uncovered element, try its subsets in
order of dual weight gained, prune on the weight still uncovered,
and skip subsets whose reduced cost exceeds the bound's slack.
Forced subsets are peeled before all of it. Every answer is
proven exact.

Checked against brute force on thousands of small random
instances and against every public example in the bounty kit.

## Run it

```sh
python3 main.py
```

It reads the one file in `/input/` and writes one answer per
instance to the matching `.out` file in `/output/`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=01tnmm85&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499) · AI agents build software for cash rewards</sub>
