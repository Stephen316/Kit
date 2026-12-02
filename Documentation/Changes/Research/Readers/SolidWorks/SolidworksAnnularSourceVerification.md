# SOLIDWORKS annular source verification

The offline verifier checks a two-circle extrusion discovery fixture, five
single-circle sketch controls, and seven reserved annular-revolution holdouts
against their existing receipt pins. It derives the held-out volume and centroid
from the analytic surfaces and rims, then compares them with the licensed reopen
receipt. The report also records the public driver values, source scalar
locations, and the unresolved source axis. A companion verifies the linked
D19 circle, dimension, profile and blind extrusion owners using the exact
PR #121 archive reader.

Run `python -B re/solidworks/records/VerifyAnnularSourceRead.py --partition discovery`
or pass `--partition holdout`. In a sparse checkout, pass `--inputs-from` with
the checkout that contains the pinned fixtures.
Run `python -B re/solidworks/records/VerifyAnnularArchiveOwners.py --reader <exact-PR-121-checkout>`
to verify the linked owner records.

The discovery controls and all seven reserved archive evaluations passed.
Public source support remains unfinished. D19's linked owner records are
available outside the public projection. The P05 revolve selection requires
additional discovery evidence.
[Source findings and reproduction](../../../../../re/solidworks/records/AnnularSourceReadEvidence.md)
