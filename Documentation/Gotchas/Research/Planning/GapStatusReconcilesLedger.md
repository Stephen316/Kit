# Gap status can reconcile the ledger

A status display may be expected to be read-only. The existing `GapProgress.status` opens the controller ledger and calls `refresh`, which can reconcile expired leases and writes under a transaction. `PipelineStatus.py --config` reuses that verification so its last verified result is current, and therefore has the same ledger and locking behavior. Use a trusted store, preserve its receipts, and expect a busy ledger to report unknown rather than starting another worker. The `--store` mode reads the cached report and ledger without requesting reconciliation, but cannot assert current verified progress.

Evidence: `status` in `re/automation/InferenceGrid/Authoring/Independent/GapProgress.py` and `refresh` in `re/automation/Ledger.py`.
