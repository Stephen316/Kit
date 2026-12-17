# A guard snapshot does not freeze a running catalogue result

The snapshot pins each plan, but the live controller can still publish
a completed result. While Run36 drained, two selections of 248 files
from the same snapshot shared only 170 original archives. The later
selection included 78 new files.

Use a trusted earlier replay report with `--match` for direct comparison.
The verifier requires every original sample and both corresponding result
hashes, then checks the bundles again. Keep the report's catalogue
result hashes with the source and decoder pins. Equal file counts alone
do not establish comparable inputs.
