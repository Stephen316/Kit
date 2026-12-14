# Version report binding in saved catalogue plans

Resubmitting a saved SOLIDWORKS catalogue plan should return the same job
definitions, submission identifiers and status records as its original run.

Adding the native report input and its decoder ID suffix unconditionally
created new decode jobs when replaying historical plans. Both historical
submission shapes failed on Linux and Windows in
[candidate 48f20bdde0](https://github.com/TryUniCAD/Kit/actions/runs/47554809213).

New plans record `solidworks_native_evidence_version` as 1. Both submission paths
bind the report and use the new ID only for that version. A historical plan
without the field retains its original definitions and IDs. The historical
process fixture omits the new field and still compares the complete reports.
