# Provisional blind depth reader

`BlindQualifiedReader.Qualify` creates an immutable provisional proof only after
rechecking the frozen dispatch allowance, exact owner claims, pinned native
receipts, training exposure, frozen training model and cycle qualification. It
compares each qualified field to the frozen candidate and records all native
control archive hashes. It does not publish to the production rule registry.

`ReadQualified` revalidates that evidence on every use before projecting onto
hash-pinned working documents. Each target must have an explicit build attestation
matching the controls, and the decoded owner must have the exact qualified shape
and scalar name. Control archives cannot be used as later working documents.
Build attestations are supplied by the caller; this reader does not independently
establish a working file's native build. Outputs remain provisional and do not
establish native application acceptance.

An offline check held the real incomplete frozen owner evidence. A simulated
receipt workflow exercised provisional revalidation and rejected an incompatible
build and changed model shape. No complete native-name receipts were available
and no native capture was started.
