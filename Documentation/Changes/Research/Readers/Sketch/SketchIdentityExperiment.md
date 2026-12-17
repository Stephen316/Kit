# Execute the retained sketch identity inventory

Task `A08c-SketchIdentityInventory` adds an executable first stage to SketchIdentity.
The parent operator can reuse authenticated discovery parts and request independent
native identity readback through the existing controller and owned process protocol.
The [procedure](../../../../../re/automation/Acceptance/SketchIdentity/README.md)
defines pins, commands, failure handling and the bounded initial dispatch.
The [registration](../../../../../re/automation/Acceptance/SketchIdentity/Registration.json)
lists supported observations and deferred authoring controls.

Point/segment IDs retain their sketch/type domain. Native API objects supply
endpoint and relation membership. Missing profile, region and parameter
correspondence remains explicit. See the
[gotcha](../../../../Gotchas/Research/Readers/Sketch/NativeIdsHaveSeparateDomains.md).

Verification: the full native collector source set compiled against the registered
34.4.1.1011 interop without launching SOLIDWORKS. Process tests cover preparation,
controller intake, supervisor registration and receipt refusal. Two cases passed
in 26.87 seconds at `c0c14b2d47ac785491e5058c08ece91737170b2b`, with the shared
planner and completeness report and no reused results. The
[source-bound proof](../../../../../re/automation/Acceptance/SketchIdentity/ProcessProof.json)
records actual scope and limitations. Native dispatch, hosted CI, configured current-head
approval and merge-group acceptance remain required and are not claimed.

Production decoding/projection/guards, conversion support, the original charge
ledger and the exhausted OwnerTrace attempt are unchanged. No native-to-archive
bijection or CAD acceptance is established.

Independent P1/P2 review required single-attempt startup and an observed zero native exit code. The identity phase now stops after its first startup failure. Its verifier requires exactly one successful matching startup record without forced cleanup or error, plus a typed zero native exit code. Startup evidence is retained with the accepted result. A non-CAD process fixture proves one failed startup only, and eight verifier scenarios cover healthy/missing/crash/retry/cleanup receipts. Native qualification remains pending.
