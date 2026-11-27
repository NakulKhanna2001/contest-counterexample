# Contest Counterexample

Find an input where two contest solutions give different answers, then shrink it to a case you can work through by hand. Bring a Python script or a compiled solver, a known-correct reference, and a generator for valid inputs. Python 3.9+ runs the tool with its standard library.

## Try it

From a checkout, run:

```sh
python3 -m contest_counterexample demo
```

Three jobs are available. Two short jobs pay 30 each. A longer job overlaps both and pays 100. The candidate picks the next job to finish, an effective strategy when maximizing **the number of jobs**. This time the objective is **total payout**.

```text
Original input (3 rows)       Reduced input (2 rows)
3                             2
0 1 30                        0 1 30
1 2 30                        0 2 100
0 2 100
reference: 100                reference: 100
candidate: 60                 candidate: 30
```

The first line counts the jobs. Each remaining line contains a start, an end, and a payout. The tool runs both programs on each reduction. Either single deletion from the two remaining jobs restores agreement.

## Generate new cases

The demo begins with a fixed teaching example. This command generates inputs using a seed, stops at the first wrong answer, and writes its reduced input in ordinary contest format:

```sh
python3 -m contest_counterexample check contest_counterexample/examples/weighted_jobs.py contest_counterexample/examples/optimal.py contest_counterexample/examples/earliest_finish.py --seed 7 --cases 50 --save witness.in
```

Replay it with either solver. These commands use shell input redirection:

```sh
python3 contest_counterexample/examples/optimal.py < witness.in
python3 contest_counterexample/examples/earliest_finish.py < witness.in
```

Use a new filename with `--save`. Without it the tool prints the result to the terminal. For a command that works outside the checkout, install with `python3 -m pip install .` in a virtual environment, then run `contest-counterexample demo`.

## Bring a problem

1. Write a Python file with `generate(rng)` and `valid(rows)`. The generator uses the supplied `random.Random` to return a list or tuple of single-line strings. The validator receives a tuple and checks whether those rows form a legal case, including after deletion. [Example problem spec](contest_counterexample/examples/weighted_jobs.py)
2. Supply two executable paths to `check`. Python scripts run with the current interpreter. Compile other languages first. Each program reads identical input from standard input, with the row count on line one, and prints its answer to standard output.
3. Choose a seed and case count. Keeping the same spec, interpreter, and seed reproduces the generator sequence. Use deterministic solvers and a problem with one correct token sequence. Output comparison ignores whitespace.

Reduction preserves row order and recalculates the count. The result is **minimal under single valid row deletions**: no such deletion reproduced two different answers. Other smaller cases can exist. A crash or timeout on a reduction attempt gets counted and skipped, so the report keeps a replayable wrong answer. The tool runs trusted, locally authored programs with the permissions of the current user. Solvers exchange UTF-8 text. `--timeout` limits each invocation (default two seconds).

| Exit status | Meaning |
| --- | --- |
| 0 | Both solvers agreed on all generated cases, or the teaching demo completed as expected. |
| 1 | The generated run found a wrong answer. The report shows both outputs. |
| 2 | The run could not establish a result, for example because of invalid input, a timeout, or a solver error. |

## Verify

```sh
python3 -m unittest discover -s tests -v
```

The tests check the scheduling reference against exhaustive search on small schedules, replay saved inputs, verify reduction on interacting rows, and exercise solver errors and timeouts through the CLI.
