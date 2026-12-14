# Historical cache stage proof mutates its supplied source root

## Expectation

A historical replay proof can appear safe to point at a normal checkout while it reads retained capture evidence.

## Actual behavior

`re/acceptance/CatalogueFailureCache20261205/RunStageProof.py` appends fault-injection text to files below its supplied source root and does not restore those files. It also names a particular historical capture path. The file is preserved as source-bound historical evidence, not a general replay command.

## Workaround

Do not run the historical script against a checkout or original evidence. Use the documented schema-2 proof with its marked private non-Git source copy, independent output and retained original hashes. Keep the historical script and its receipt bytes unchanged.
