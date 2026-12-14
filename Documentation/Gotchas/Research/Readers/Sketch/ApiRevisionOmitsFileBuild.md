# Native API revision omits the installed file build

Expectation: `SketchIdentity.json`'s `exact_application_build` includes all four
components of the installed executable version.

Actual: the admitted build `34.4.1.1011` reports `34.4.1` through the native API.
That value is stored under `exact_application_build`. Requiring the four-part
string when verifying that field rejects the independently admitted inventories.

Workaround: record the API revision and installed file build as separate evidence.
Validate the former as `34.4.1` in the offline comparison and retain the parent's
registered-installation admission for the latter. Never infer the missing fourth
component from the API string. See the
[source-bound findings](../../../../../re/automation/Acceptance/SketchCorrelation/Findings.md).
