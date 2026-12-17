# Edit differentials in catalogue decoding

SW-AUTO-PIPELINE extends the discovery decoder above #740. Both resident and
one-shot workers compare part timeline records before discarding unresolved
neutral values. Each group needs distinct baseline A, baseline B, inch and
edit archives. Only same-length rows at matching timeline indices with the
same item ID and definition type participate. Candidate ranges change under
an edit while remaining stable across the three controls. Numeric hypotheses
require a fresh verified case bound to the same bundle. They compare little
endian doubles across every retained role, including unit conversions.

Read edit_differentials in the catalogue.decode result records. Offsets are
relative to record_data. Missing controls and exhausted budgets remain held.
Each save permits 512 records and one MiB of record data. Each group permits
256 ranges and 128 exact matches. A timeline ID is a comparison key only.
The worker neither changes existing decode status nor grants publication.

Run CheckEditReplay.py with the retained Run36 root. It opens the ledger
read-only and invokes DecodeWorker.py in disposable sessions under the current
clean revision. Two runs at acb8cc04cb returned identical receipts for twelve
saves. The three draft groups retained 20, 17 and 23 ranges. Each produced
two exact radian hypotheses. See re/automation/Acceptance/EditDifferentials/Discovery.json.
No native call or independent qualification was performed.
