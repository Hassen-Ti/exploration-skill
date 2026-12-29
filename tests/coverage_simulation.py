"""How wrong is the coverage a witness measures? Free: no agent is called.

    python3 tests/coverage_simulation.py

A bag of known size, rounds of 30 entries without replacement, then a witness
of 30. `skew` says how much better known the first entries are than the last:
0 is a fair draw, and with 1 entry number 10 comes to mind 10 times less often
than the first. Agents are somewhere in between, nobody knows where.
"""

import math
import random

ROUNDS, CELLS, RUNS = 8, 30, 60


def draw(weights, count, out=()):
    """`count` entries without replacement, the best known ones more often."""
    keys = sorted((-math.log(random.random()) / w, i) for i, w in enumerate(weights) if i not in out)
    return {i for _, i in keys[:count]}


def main():
    random.seed(1)
    print("skew  bag  true coverage -> measured, after each round")
    for skew in (0, 0.5, 1, 1.5):
        for size in (100, 400):
            weights = [1 / (i + 1) ** skew for i in range(size)]
            totals = {}
            for _ in range(RUNS):
                found = set()
                for turn in range(1, ROUNDS + 1):
                    found |= draw(weights, CELLS, found)
                    if len(found) >= size:
                        break
                    again = len(draw(weights, CELLS) & found) / CELLS
                    true, said = totals.get(turn, (0, 0))
                    totals[turn] = (true + len(found) / size / RUNS, said + again / RUNS)
            print(f"{skew:4}  {size:3}  " + "  ".join(
                f"{true:.0%}->{said:.0%}" for true, said in totals.values()))


if __name__ == "__main__":
    main()
