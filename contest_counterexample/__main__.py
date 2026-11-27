"""Run a known example, or compare two local solvers with generated inputs."""

import argparse
import math
import os
import random
import runpy
import subprocess
import sys
from pathlib import Path

from .engine import Answers, Rows, SolverError, encode, find_witness


def positive_count(value: str) -> int:
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("expected a positive count")
    return count


def positive_seconds(value: str) -> float:
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError("expected a finite positive timeout")
    return seconds


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="find and shrink the scheduling example")
    check = commands.add_parser("check", help="compare two local solvers")
    check.add_argument("problem", type=Path, help="Python file with generate(rng) and valid(rows)")
    check.add_argument("reference", type=Path, help="Python script or native executable with the known-correct solution")
    check.add_argument("candidate", type=Path, help="Python script or native executable to check")
    check.add_argument("--seed", type=int, default=0, help="random seed (default: 0)")
    check.add_argument("--cases", type=positive_count, default=50, help="maximum cases (default: 50)")
    for command in (demo, check):
        command.add_argument("--timeout", type=positive_seconds, default=2.0,
                             help="seconds per solver invocation (default: 2)")
        command.add_argument("--save", type=Path, metavar="FILE",
                             help="write the reduced input to a new file")
    return parser


def solver_command(path: Path) -> list[str]:
    path = path.expanduser().resolve()
    if not path.is_file():
        raise ValueError(f"solver file does not exist: {path}")
    return [sys.executable, str(path)] if path.suffix.lower() == ".py" else [str(path)]


def run_solver(command: list[str], label: str, input_text: str, timeout: float) -> str:
    try:
        result = subprocess.run(command, input=input_text, capture_output=True,
                                encoding="utf-8", timeout=timeout,
                                env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    except subprocess.TimeoutExpired as error:
        raise SolverError(f"{label} timed out after {timeout:g}s") from error
    except (OSError, UnicodeError) as error:
        raise SolverError(f"{label} could not run or return UTF-8 output: {error}") from error
    if result.returncode:
        detail = result.stderr.strip()[-500:] or "(no stderr)"
        raise SolverError(f"{label} exited with status {result.returncode}: {detail}")
    return result.stdout.rstrip("\r\n")


def display(label: str, rows: Rows, answers: Answers) -> None:
    unit = "row" if len(rows) == 1 else "rows"
    print(f"{label} ({len(rows)} {unit})")
    print(encode(rows), end="")
    print(f"  reference: {answers.reference or '<empty>'}")
    print(f"  candidate: {answers.candidate or '<empty>'}")


def run(args: argparse.Namespace) -> int:
    demo = args.command == "demo"
    if demo:
        from .examples import weighted_jobs

        folder = Path(weighted_jobs.__file__).parent
        cases = [weighted_jobs.DEMO_ROWS]
        valid = weighted_jobs.valid
        reference = solver_command(folder / "optimal.py")
        candidate = solver_command(folder / "earliest_finish.py")
        print("Weighted scheduling: optimal payout vs. earliest finish")
    else:
        spec = runpy.run_path(str(args.problem.expanduser().resolve()))
        generate = spec.get("generate")
        valid = spec.get("valid")
        if not callable(generate) or not callable(valid):
            raise ValueError("the problem file must define generate(rng) and valid(rows)")
        rng = random.Random(args.seed)
        cases = (generate(rng) for _ in range(args.cases))
        reference = solver_command(args.reference)
        candidate = solver_command(args.candidate)
        print(f"Testing up to {args.cases} cases with seed {args.seed}")

    def compare(rows: Rows) -> Answers:
        data = encode(rows)
        expected = run_solver(reference, "reference", data, args.timeout)
        actual = run_solver(candidate, "candidate", data, args.timeout)
        return Answers(expected, actual)

    witness = find_witness(cases, valid, compare)
    if witness is None:
        if demo:
            raise ValueError("expected the example to expose a wrong answer")
        print(f"No disagreement in {args.cases} generated cases.")
        return 0

    print(f"Wrong answer on case {witness.number}\n")
    display("Original input", witness.original, witness.original_answers)
    print()
    display("Reduced input", witness.reduced, witness.reduced_answers)
    print("No valid single-row deletion reproduced two different answers.")
    if witness.skipped_solver_errors:
        print(f"Skipped {witness.skipped_solver_errors} reduction attempts with solver errors.")
    if args.save:
        with args.save.expanduser().open("x", encoding="utf-8", newline="\n") as output:
            output.write(encode(witness.reduced))
        print(f"Saved to {args.save}")
    return 0 if demo else 1


def main() -> int:
    args = make_parser().parse_args()
    try:
        return run(args)
    except Exception as error:
        # Problem specifications are user-supplied Python and may raise their own errors.
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
