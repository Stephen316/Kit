# Generated configuration identities can repeat

Expected: every generated configuration envelope has identities disjoint from its source archive.

Actual: preparation retains configuration roles and semantic camera and parameter requests, while dropping source identities.
Generation derives its asset and configuration identities deterministically from that request, timestamp and role.
Using a generated candidate as the next source with the same request and timestamp therefore repeats those identities and archive bytes.

Treat different identities on the tracked vendor-saved controls as a measured property of those controls.
Do not claim universal freshness or source disjointness from deterministic generation.
Keep the distinction between table and rule role identities, matching serializer ownership and the strict read-only contract.

The [archive process regression](../../../../../../tests/Convert/Api/Fusion/SavedConfig/SavedConfigRepeatTests.py) checks generated-source replay without the original candidate available in its replay directory.
This is offline reader and generator evidence; native Fusion acceptance remains unclaimed.
