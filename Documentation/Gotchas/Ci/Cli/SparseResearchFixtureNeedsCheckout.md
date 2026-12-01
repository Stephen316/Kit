# Materialize the separate research checkout

The CLI compatibility harness requires `ResearchCheckout` at the repository root, with both checkouts on the exact `GITHUB_SHA` revision.
It rejects an absent fixture, a different location or a missing SDK.

A clone created with `--no-checkout` can remain without working files after configuring sparse paths.
In the local verification, `sparse-checkout set --cone src re/automation Cli` set the selection but did not create `src/convert` until the detached checkout command ran.

After configuring sparse paths, explicitly check out the pinned full revision and confirm that the SDK and research runner exist before running the CLI cases.
Use the documented environment values for that same revision.
Do not substitute a different existing checkout or weaken the harness's revision checks.

The corrected two-checkout run at `76588544a8773880c517bdd846081d204e68fa59` passed both Fusion round trips and both invalid-source refusals in 34.06 seconds.
This is offline CLI process evidence, separate from native CAD acceptance.
