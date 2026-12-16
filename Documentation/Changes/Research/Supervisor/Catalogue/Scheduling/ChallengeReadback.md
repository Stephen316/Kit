# Automatic challenge readback

Set `challenge_reports` in a pinned research supervisor configuration to
the absolute Challenges directory. Enable the registry. Each child folder
must contain a fresh-process SOLIDWORKS Report.json with local archives.
Keep the guard snapshot, FieldCycle.json and worker configurations together.
Stage the new supervisor through the existing guarded handover.

The supervisor runs ReadChallenges.py when the report set, archive bytes
or registered rules change. It selects the recipe and switch projections,
checks the build and archive fingerprints through the pinned workers and
publishes Readback.json under a content-addressed Readback directory.
Inspect held rows and Readback.log before retrying. An unchanged failed
attempt remains held. A running projection finishes independently on stop.

For a separate offline batch run
`python -B ReadChallenges.py CONFIG CHALLENGES NEW_OUTPUT RUNNER_CHECKOUT`
from the authoring directory. Exit 3 means at least one held row.
Use trusted capture directories only. These projections do not qualify
complete features, unregistered recipes, or production conversion.

At revision 29d9371599 an isolated supervisor readback against the retained
equal-angle two-direction revolve challenge on build 34.4.1 returned eight
projections and zero holds. Two further checks reused the receipt. An earlier
isolated run missing FieldCycle.json held all eight rows and exited 3.
No new native capture was requested.
