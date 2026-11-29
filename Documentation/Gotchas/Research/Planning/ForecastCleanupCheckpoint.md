# Forecast cleanup overwrites its checkpoint

`ClearForecasts.py` writes `Documentation/Planning/ForecastRemoval.json` even
without `--apply`. This path is a cumulative checkpoint, not an immutable run
receipt. Treating it as an archive invalidates recorded hashes on the next run.

Keep dated run receipts at separate paths. The preserved earlier and later reports
are listed in [the history manifest](../../../Planning/ForecastRemovalHistory.json).
Seed the mutable checkpoint with the union of their cleared IDs and scopes and
their prior errors before continuing cleanup. The existing command then carries
that history forward instead of starting from only one archived batch.

Before publishing another run, archive its checkpoint under a distinct filename
and extend the manifest with its hash and deduplicated counts. Never overwrite an
existing archive. See [the cleanup procedure](../../../Changes/Planning/PlanningImportCompletion.md#cleanup-checkpoint).
