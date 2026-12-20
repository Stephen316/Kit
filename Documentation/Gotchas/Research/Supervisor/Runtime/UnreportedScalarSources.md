# Rejected saves can precede scalar history

An unchanged catalogue checkpoint can appear current while a rejected case
has already written parts. In batch `37aece19d71e3a31`, both focus-3
baselines remained on disk after a variant save timeout. Neither digest
was in the registry ledger at the stopped handoff. The final history scan
only runs at drain, and a rejected recipe can skip learning entirely.

Keep the pending marker with the campaign and let the registry reconcile
the native folders and receipts through drain. Use the updated working
reader. Verify the resulting exclusions before claiming source independence,
especially for captures made before the marker was introduced.
