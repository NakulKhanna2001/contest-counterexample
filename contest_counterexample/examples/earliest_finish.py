"""Deliberately wrong for weighted jobs: choose each next job by earliest finish."""

import sys


def greedy_payout(jobs: list[tuple[int, int, int]]) -> int:
    total = 0
    available_at = 0
    for start, end, value in sorted(jobs, key=lambda job: (job[1], job[0])):
        if start >= available_at:
            total += value
            available_at = end
    return total


if __name__ == "__main__":
    count = int(sys.stdin.readline())
    jobs = [tuple(map(int, sys.stdin.readline().split())) for _ in range(count)]
    print(greedy_payout(jobs))
