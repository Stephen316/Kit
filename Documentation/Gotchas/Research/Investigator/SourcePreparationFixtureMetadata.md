# Source preparation fixtures need runtime metadata

## Expectation

The investigator source-preparation recovery process can complete against its minimal Git fixture.

## Actual behavior

Runtime fingerprint admission requires nonempty `pyproject.toml` and `uv.lock` in every prepared checkout. A fixture containing only source and documentation now fails its final recovery attempt before it can record completion.

## Workaround

Include both tracked metadata files in the fixture and retain the same interrupted-checkout and lock-recovery assertions. This does not relax admission for real runtimes.
