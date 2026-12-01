# Require native generation color readback

The saved-cuboid generation measurement harness now requires the effective appearance's complete RGBA tuple and its equality to the request before observing optional presentation properties.
An unavailable color property, an API read failure, or a mismatched channel fails the native stage and preserves its failed receipt through the existing cleanup path.
Errors from the broader presentation observation remain recorded separately.
Material and appearance API gotchas are grouped under `Api/Materials/`, with their maintained links updated, to keep the combined stack within the directory-density policy.

Use the existing `MeasureGeneration.py SOURCE OUTPUT` preparation command with a fresh output directory.
It pins the changed runner digest; previously prepared stage scripts must be prepared again.

Verification: the edited runner parses successfully, and the actual preparation process emits digest-pinned scripts from a valid staged input.
No Fusion process was run for this repair. Earlier receipts are historical evidence and do not qualify the changed harness or establish an unread color value.
The historical generation plan and constructor entry explicitly leave effective native RGBA agreement unqualified until raw candidate/control color observations are audited or the repaired harness produces new measurements.
