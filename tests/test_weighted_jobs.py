import itertools
import random
import subprocess
import sys
import unittest
from pathlib import Path


EXAMPLES = Path(__file__).resolve().parents[1] / "contest_counterexample" / "examples"


def run_solver(script, rows):
    completed = subprocess.run(
        [sys.executable, "-I", str(EXAMPLES / script)],
        input="\n".join([str(len(rows)), *rows]) + "\n",
        text=True,
        capture_output=True,
        timeout=5,
    )
    if completed.returncode:
        raise AssertionError(f"{script} could not solve the input: {completed.stderr}")
    return int(completed.stdout.strip())


def brute_force_payout(jobs):
    best = 0
    for size in range(1, len(jobs) + 1):
        for selection in itertools.combinations(jobs, size):
            ordered = sorted(selection)
            if all(left[1] <= right[0] for left, right in zip(ordered, ordered[1:])):
                best = max(best, sum(value for _, _, value in ordered))
    return best


class WeightedSolverTests(unittest.TestCase):
    def test_demo_exposes_earliest_finish_wrong_answer(self):
        rows = ("0 1 30", "1 2 30", "0 2 100")
        self.assertEqual(run_solver("optimal.py", rows), 100)
        self.assertEqual(run_solver("earliest_finish.py", rows), 60)

    def test_two_job_disagreement_disappears_after_either_single_deletion(self):
        rows = ("0 1 30", "0 2 100")
        self.assertEqual(run_solver("optimal.py", rows), 100)
        self.assertEqual(run_solver("earliest_finish.py", rows), 30)
        for remaining, expected in [((rows[0],), 30), ((rows[1],), 100), ((), 0)]:
            with self.subTest(remaining=remaining):
                self.assertEqual(run_solver("optimal.py", remaining), expected)
                self.assertEqual(run_solver("earliest_finish.py", remaining), expected)

    def test_half_open_intervals_and_duplicate_times(self):
        rows = ("2 3 50", "0 2 3", "0 2 40")
        self.assertEqual(run_solver("optimal.py", rows), 90)
        self.assertEqual(run_solver("earliest_finish.py", rows), 53)

    def test_reference_matches_exhaustive_small_schedules(self):
        from contest_counterexample.examples.optimal import best_payout

        rng = random.Random(417)
        for trial in range(60):
            jobs = []
            for _ in range(rng.randrange(9)):
                start = rng.randrange(8)
                jobs.append((start, start + rng.randint(1, 4), rng.randint(1, 12)))
            with self.subTest(trial=trial):
                self.assertEqual(best_payout(jobs), brute_force_payout(jobs))


class WeightedModelTests(unittest.TestCase):
    def test_seeded_records_are_repeatable_valid_and_varied(self):
        from contest_counterexample.examples.weighted_jobs import generate, valid

        first = random.Random(27)
        second = random.Random(27)
        samples = [tuple(generate(first)) for _ in range(20)]
        self.assertEqual(samples, [tuple(generate(second)) for _ in range(20)])
        self.assertTrue(all(valid(rows) for rows in samples))
        self.assertGreater(len(set(samples)), 1)

    def test_input_model_excludes_invalid_rows_and_accepts_empty(self):
        from contest_counterexample.examples.weighted_jobs import DEMO_ROWS, MAX_JOBS, valid

        self.assertEqual(DEMO_ROWS, ("0 1 30", "1 2 30", "0 2 100"))
        for rows in [(), DEMO_ROWS, ("0 1 1",) * MAX_JOBS]:
            self.assertTrue(valid(rows))
        invalid = [
            ("1 1 2",), ("3 2 1",), ("-1 2 3",), ("0 2 0",), ("0 2 -1",),
            ("",), ("0 1",), ("0 1 2 3",), ("0 1 many",), ("0\n1 3",),
            ("0 1 1",) * (MAX_JOBS + 1),
        ]
        for rows in invalid:
            with self.subTest(first=rows[:1], count=len(rows)):
                self.assertFalse(valid(rows))
