# Saved repair proposals need recoverable staging

Expected: restarting after a provider proposal resumes its source edits without another provider charge.

Observed in independent source review: the first evidence-retry implementation saved the proposal before staging, returned an unstaged saved candidate on restart, and included current module contents in its retry key. A partial edit could therefore change the key and reserve another call.

Use the acquired-evidence transaction identity, retained original source snapshot and per-module staging journal. Recovery accepts each file only at its original or proposed digest. It records an already-written file through the normal source-edit boundary, completes the remaining modules and refuses an independent conflicting edit. The same saved candidate never authorizes a second provider call. The process regression simulates interruption before the first edit and after one of two modules.

See [automatic evidence repairs](../../../Changes/Research/Investigator/AutomaticEvidenceRepairLoop.md).
