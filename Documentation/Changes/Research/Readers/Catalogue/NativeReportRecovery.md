# Native report recovery

The resident reader previously applied one 200,000-node metadata allowance to a whole batch of native reports.
Four retained batches contained 219,200–268,392 nodes, while every individual case contained fewer than 28,326 nodes.
All were at depth 18 or below; the depth guard was not the cause.

Native reports now validate their envelope and each case independently.
The 16 MiB byte allowance, 200,000-node allowance per case, original absolute depth limit, duplicate-key rejection and nonfinite-number rejection remain enforced.
Both resident decoding and retained catalogue replay use the same parser.
Report and source hashes, accepted capture identity, selected-case uniqueness, archive rosters and fresh-process evidence checks remain enforced.

## Automatic tooling recovery

Add `--tooling-repair` to an authorized `kit run solidworks --capture-priority --codex-repair PROFILE` programme.
The explicit option authorizes sharing the native-report parser source and sanitized tooling failure measurements with the configured provider.
It does not share raw CAD data or private paths.
This setting becomes part of the controller binding and repair snapshot key.
Use a new programme when changing that authorization; existing pins are never silently rewritten.

Failed supervisor snapshots enter a tooling lane before semantic adapter repairs.
It first runs the current reader against every retained native-verified case in an isolated container.
If the fixed reader can recover the data, it saves a new offline replay without spending a model call.
If parsing still fails, a source-only agent can propose changes to `re/automation/InferenceGrid/Authoring/NativeReport.py`.
The agent receives source, exception class, source-module basenames/line numbers and diagnostic digests.
Raw CAD files and absolute paths remain local.

The tooling lane uses the same repair lock and counts its durable request reservations against the existing cumulative allowance.
An interrupted request is charged and is not retried blindly.
Candidates execute only in a read-only, network-disabled, unprivileged container with resource limits and no writable host mount.
The host verifier requires rejection guards, type-exact unchanged report contents, native binding checks and replay of all retained cases before writing its own evidence receipts.
A passing candidate is used only for that isolated offline recovery; its patch is retained for normal repository review.
The original catalogue remains failed, host code is not hot-patched, and native or portable acceptance is never inferred.

This is bounded automatic recovery, not a guarantee that every future exception is repairable.
Failures outside the parser's scope, missing evidence, unavailable infrastructure or failed verification remain explicit blockers.
Ready native work continues independently.

For the latest failed retained catalogue, run the same recovery separately without changing its original controller binding:

```text
python /checkout/re/automation/EncoderRoundTrip/ToolingRepair.py --root /checkout --catalogue /run/Catalogue/CatalogueResult.json --sha256 REPORT_SHA256 --store /run/Catalogue/Store --profile /local/RepairProfile.json --state /local/RetainedRepairState --native-base ORIGINAL_NATIVE_SHA
```

The replay SDK revision and the original native revision are recorded separately.
Historical chunk recovery requires its sealed reader sidecar; standalone recovery is limited to the latest report beside its current reader sidecar.

## Verification

The process regression fixture exceeds the failed batch size and checks single-case and batch parsing alongside fifteen rejection/identity checks.
Six separate provider/verifier process scenarios passed at `c59b4b215551e327dc245b20ca42a3aa08e7a06c`: baseline recovery, qualified candidate, refuted candidate, exhausted allowance, interrupted reservation, and unrelated reader failure.
The retained replay under composed SDK/controller `2e3477e8ccf7ea3e0b5fa0f2ffd6dd18cb6f90bd` processed all 50 verified cases and 464 archives without the original metadata rejection; all remain semantically unresolved.
The next native batch is using `418054187812fcd21d275d172081b2cc7ef10eaa` for twelve previously unverified cases, preserving both original unmerged research revisions and the corrected reader.
The existing seven capture-priority and four serial-compatibility scenarios also pass at the corrected revision in 233.55 seconds, giving seventeen passing process scenarios overall.
The broader 27-case qualification campaign is queued behind the healthy native completion of that retry batch, sharing the same 41 remaining calls and excluding P05 holdouts.
See [capture-mode selection](../../../../Gotchas/Research/Authoring/DiscoveryModeOmitsQualificationBuilders.md) for why a discovery run omits those existing builders.
The [owning register](../../../../Reference/Research/AutomationSteps.md#a08-readerrecovery) records the current review and acceptance limits.
Remote CI, configured review and merge-group acceptance are separate gates.
