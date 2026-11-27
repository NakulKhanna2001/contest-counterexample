import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
TOOL = [PYTHON, "-m", "contest_counterexample"]


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.spec = self.write("problem.py",
            "def generate(rng): return ['A', 'keep', 'B']\n"
            "def valid(rows): return len(rows) >= 1\n")
        self.oracle = self.write("ref.py",
            "import sys\nrows = sys.stdin.read().splitlines()[1:]\n"
            "print(1 if 'keep' in rows else 0)\n")
        self.wrong = self.write("wrong.py", "print(0)\n")

    def write(self, name, content):
        path = self.path / name
        path.write_text(content, encoding="utf-8")
        return path

    def run_tool(self, *args):
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        return subprocess.run([*TOOL, *map(str, args)], cwd=self.path, env=env,
                              capture_output=True, text=True, timeout=20)

    def check(self, *opts, candidate=None, reference=None):
        return self.run_tool("check", self.spec, reference or self.oracle,
                             candidate or self.wrong, "--cases", "1", *opts)

    def test_finds_and_exports_a_valid_replayable_input(self):
        artifact = self.path / "counterexample.in"
        p = self.check("--seed", "23", "--save", artifact)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("seed 23", p.stdout)
        self.assertIn("3 rows", p.stdout)
        self.assertIn("1 row", p.stdout)
        self.assertEqual(artifact.read_text(), "1\nkeep\n")
        for program, expected in [(self.oracle, "1"), (self.wrong, "0")]:
            run = subprocess.run([PYTHON, program], input=artifact.read_text(),
                                 text=True, capture_output=True, check=True)
            self.assertEqual(run.stdout.strip(), expected)

    def test_equality_ignores_whitespace_and_never_saves_on_success(self):
        reference = self.write("answer.py", "print('5  8')\n")
        candidate = self.write("multiline.py", "print(' 5\\n8  ')\n")
        artifact = self.path / "unused.in"
        p = self.check("--save", artifact, reference=reference, candidate=candidate)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("No disagreement", p.stdout)
        self.assertFalse(artifact.exists())

    def test_reference_error_is_distinct_from_a_wrong_answer(self):
        broken = self.write("broken.py", "raise ValueError('bad oracle')\n")
        p = self.check(reference=broken)
        self.assertEqual(p.returncode, 2)
        self.assertIn("reference", p.stderr.lower())
        self.assertIn("bad oracle", p.stderr)

    def test_candidate_timeout_is_distinct_from_a_wrong_answer(self):
        slow = self.write("slow.py", "import time\ntime.sleep(5)\n")
        p = self.check("--timeout", "0.5", candidate=slow)
        self.assertEqual(p.returncode, 2)
        self.assertIn("candidate", p.stderr.lower())
        self.assertIn("timed out", p.stderr.lower())

    def test_a_different_error_during_reduction_keeps_the_wrong_answer(self):
        self.write("problem.py", "def generate(rng): return ['keep', 'noise']\n"
                                 "def valid(rows): return bool(rows)\n")
        candidate = self.write("sometimes.py",
            "import sys\nrows = sys.stdin.read().splitlines()[1:]\n"
            "if rows == ['noise']: raise ValueError('different failure')\n"
            "print(0)\n")
        artifact = self.path / "smaller.in"
        p = self.check("--save", artifact, candidate=candidate)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(artifact.read_text(), "1\nkeep\n")
        self.assertIn("solver error", p.stdout.lower())

    def test_python_solvers_exchange_utf8_even_if_local_stdio_uses_another_encoding(self):
        self.write("problem.py",
                   "def generate(rng): return ['café']\n"
                   "def valid(rows): return True\n")
        candidate = self.write("utf8.py", "print('café')\n")
        env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING="cp1252")
        p = subprocess.run([*TOOL, "check", self.spec, candidate, candidate,
                            "--cases", "1"], cwd=self.path, env=env, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_invalid_generated_case_is_an_error_before_running_solvers(self):
        self.write("problem.py", "def generate(rng): return ['bad']\n"
                                 "def valid(rows): return False\n")
        p = self.check()
        self.assertEqual(p.returncode, 2)
        self.assertIn("invalid", p.stderr.lower())
        self.assertIn("case 1", p.stderr)

    def test_save_never_overwrites_an_existing_file(self):
        artifact = self.write("existing.in", "valuable\n")
        p = self.check("--save", artifact)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(artifact.read_text(), "valuable\n")

    def test_bad_generation_count_is_rejected(self):
        p = self.check("--cases", "0")
        self.assertEqual(p.returncode, 2)
        self.assertIn("positive", p.stderr)

    def test_cli_demo_explains_both_results_and_succeeds(self):
        p = self.run_tool("demo")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("100", p.stdout)
        self.assertIn("60", p.stdout)
        self.assertIn("30", p.stdout)
        self.assertIn("2 rows", p.stdout)
