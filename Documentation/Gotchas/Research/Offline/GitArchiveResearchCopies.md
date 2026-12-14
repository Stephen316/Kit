# Git archives can omit research proof sources

## Expectation

An explicit `git archive` path list can appear sufficient to make a complete offline research source copy.

## Actual behavior

Repository export attributes omit `re/`, including explicitly selected research tools.
A partial clone can also fetch a missing archive blob, even when its clean working-tree file exists.
The cache proof encountered both behaviors before completing its final replay.

## Workaround

Make an unused private copy from the clean tracked index when archive export is unsuitable.
Verify copied bytes against each indexed Git blob identity and record their SHA-256 manifest.
Retain the source revision, captured verifier pins, and the original evidence hashes.
Keep fault injection inside the marked private copy.
Do not change export attributes or the tracked source for the experiment.

The [cache proof](https://github.com/TryUniCAD/Kit/blob/1eab2f81096dabfb57b2cd505fc85ca08a9b7795/re/acceptance/CatalogueFailureCache20261205/SchemaProof.json) retains the successful replay evidence.
The [failed attempt](https://github.com/TryUniCAD/Kit/blob/1eab2f81096dabfb57b2cd505fc85ca08a9b7795/re/acceptance/CatalogueFailureCache20261205/FailedArchiveAttempt.json) records the unavailable archive blob and unchanged originals.

The [cache proof](../../../../re/acceptance/CatalogueFailureCache20261205/SchemaProof.json) retains the successful replay evidence.
The [failed attempt](../../../../re/acceptance/CatalogueFailureCache20261205/FailedArchiveAttempt.json) records the unavailable archive blob and unchanged originals.
