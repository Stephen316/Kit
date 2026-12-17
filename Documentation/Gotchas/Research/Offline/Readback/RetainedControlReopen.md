# Desktop controls remain open during a group

Expecting a new stock open in every case incorrectly rejects healthy captures.
The author and the independent reopen process each open the stock document
before their own group. Each retains it read-only for subsequent checks.
The final check therefore reports `open_call_performed` as false.

Require the clean initial open, matching pinned stock, the retained recheck
and both independent owners. A retained recheck alone cannot establish
a fresh native open. See the [checkpoint verifier](../../../../../re/automation/NativeAcceptance/CatalogueReadback/ReadCheckpoint.py).
