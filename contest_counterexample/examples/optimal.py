"""Reference solver for maximum payout from nonoverlapping half-open intervals."""

import sys
from bisect import bisect_right


def best_payout(jobs: list[tuple[int, int, int]]) -> int:
    ordered = sorted(jobs, key=lambda job: job[1])
    ends = [end for _, end, _ in ordered]
    # best[k] is the optimum among the first k jobs in finish-time order.
    best = [0]
    for index, (start, _, payout) in enumerate(ordered):
        compatible = bisect_right(ends, start, 0, index)
        best.append(max(best[-1], best[compatible] + payout))
    return best[-1]


if __name__ == "__main__":
    count = int(sys.stdin.readline())
    jobs = [tuple(map(int, sys.stdin.readline().split())) for _ in range(count)]
    print(best_payout(jobs))
