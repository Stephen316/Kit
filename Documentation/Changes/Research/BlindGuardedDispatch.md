# Guarded blind control dispatch

`BlindDispatch.Dispatch` handles at most one frozen control request per call.
A zero budget remains inactive. For a positive fixed allowance it verifies the
frozen requests, capture checkout, owner configuration and host pins, and the
existing owner guard before recording a durable charge. An interrupted or failed
charge remains held for owner recovery and is never automatically repeated.
Completed receipts are pinned in the ledger. The validation role requires both
training receipts and a pinned `TrainingModel.json`.

`FreezeTraining` reads the two verified owner claims and reports, requires their
recorded exposure and disjointness, and freezes candidates for the exact target
shape without reading validation controls. This does not publish a rule. The
caller must bind later validation to this frozen candidate and enforce the rest
of the learning pipeline's qualification and registry gates.

An offline smoke with the current zero-budget profile returned held without
creating a ledger. A simulated interruption verified that a charge blocks replay
and that validation waits for training. No native capture was started and the
full owner receipt path has not been exercised for native-name controls.
