# A worker identity must not include its output folders

Expectation: hashing everything a worker command names makes its job identity exact.

Actual behavior: a command also names the folders the worker writes, such as an
output or rule store. Their content changes when the worker finishes, so the same
job gets a new identity and runs again without end.

Workaround: `GapIntake.fingerprint(argv, folders=False)` pins files only. Ranking
inputs, which no step writes, still pin whole folders. `CheckUnattended.py` fails if
the frozen rule is evaluated more than once.
