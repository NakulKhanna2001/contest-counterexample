"""Compare single-answer contest cases and reduce confirmed wrong answers."""

from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Sequence


Rows = tuple[str, ...]


class SolverError(Exception):
    """A solver did not produce a usable answer."""


def encode(rows: Rows) -> str:
    """The first line counts the remaining records, including an empty case."""
    return "\n".join((str(len(rows)), *rows)) + "\n"


@dataclass(frozen=True)
class Answers:
    reference: str
    candidate: str

    def differ(self) -> bool:
        return self.reference.split() != self.candidate.split()


@dataclass(frozen=True)
class Witness:
    number: int
    original: Rows
    original_answers: Answers
    reduced: Rows
    reduced_answers: Answers
    skipped_solver_errors: int


def minimize(rows: Rows, preserves_failure: Callable[[Rows], bool]) -> Rows:
    """Delete chunks, finishing with all single deletions of the last witness."""
    partitions = 2
    while rows:
        width = (len(rows) + partitions - 1) // partitions
        for start in range(0, len(rows), width):
            trial = rows[:start] + rows[start + width:]
            if preserves_failure(trial):
                rows = trial
                partitions = max(2, partitions - 1)
                break
        else:
            if width == 1:
                break
            partitions = min(len(rows), partitions * 2)
    return rows


def find_witness(cases: Iterable[Sequence[str]], valid: Callable[[Rows], bool],
                 compare: Callable[[Rows], Answers]) -> Optional[Witness]:
    for number, raw in enumerate(cases, start=1):
        if not isinstance(raw, (tuple, list)) or any(
            not isinstance(row, str) or "\n" in row or "\r" in row for row in raw
        ):
            raise ValueError(f"case {number}: generate() must return a list or tuple of single-line strings")
        rows = tuple(raw)
        if not valid(rows):
            raise ValueError(f"case {number}: generator produced an invalid input")
        original = compare(rows)
        if original.differ():
            skipped = 0

            def still_a_wrong_answer(trial: Rows) -> bool:
                nonlocal skipped
                if not valid(trial):
                    return False
                try:
                    return compare(trial).differ()
                except SolverError:
                    # A crash on a smaller input is a different result from two answers that disagree.
                    skipped += 1
                    return False

            reduced = minimize(rows, still_a_wrong_answer)
            replayed = compare(reduced)
            if not replayed.differ():
                raise ValueError(f"case {number}: the solvers disagreed earlier but agreed on replay")
            return Witness(number, rows, original, reduced, replayed, skipped)
    return None
