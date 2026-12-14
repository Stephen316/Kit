# A running guard retains its startup deployment

## Expectation

Changing a saved deployment receipt appears to select another source for the next unstarted cohort.

## Observation

The deployed `GuardCandidateV2.py` reads `Deployment.json` once before its loop.
It retains the source path, revision and cohort list in memory.
Changing the file cannot switch that running process.
Restarting it without preserving its live child ownership can lose supervisor accounting.

## Workaround

Use a new receipt and guard instance.
Wait for an idle boundary, or explicitly adopt the existing supervisor with its verified creation identity and command.
Preserve the active cohort's source, configuration, ledger and process tree.
Use the new pin only for fresh cohorts and refills.
Retain the old receipt and custody evidence.
Never terminate the capture process tree to switch a prepared successor.

See the [combined capture pin](../../../../../Changes/Research/Workers/SolidWorks/Operations/CombinedCapturePin.md) and its external handover receipt.
