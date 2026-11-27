import unittest

from contest_counterexample.engine import minimize


class ReductionTests(unittest.TestCase):
    def test_removes_noise_and_keeps_the_interacting_rows_in_order(self):
        rows = ("noise", "second", "noise", "first", "noise")

        def fails(case):
            return "first" in case and "second" in case

        result = minimize(rows, fails)
        self.assertEqual(result, ("second", "first"))
        for i in range(len(result)):
            self.assertFalse(fails(result[:i] + result[i + 1:]))

    def test_can_find_an_empty_witness(self):
        self.assertEqual(minimize(("row",), lambda case: True), ())

    def test_preserves_a_single_essential_row(self):
        self.assertEqual(minimize(("row",), lambda case: bool(case)), ("row",))

    def test_checks_single_deletions_again_after_other_rows_change(self):
        preserves = {("a", "b", "c"), ("a", "c"), ("c",)}
        result = minimize(("a", "b", "c"), lambda case: case in preserves)
        self.assertEqual(result, ("c",))
