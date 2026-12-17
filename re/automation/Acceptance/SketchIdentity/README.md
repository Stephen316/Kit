# SketchIdentity retained discovery inventory

New source emits [version 2 owner scope metadata](OwnerScope.md).
Legacy version 1 verification remains available without owner scope claims.

This is the first executable inventory stage, not a decoder repair or identity
bijection. [Registration.json](Registration.json) lists observations and deferred
controls. Parent remains the sole native oracle owner. No native experiment ran
during implementation.

## Source and admission

Base dependency: PR #546 at `40b3b537d80a57d2f27f4e6d461ce172d082b450`.
Investigator dependency: PR #545 at `b44ace1dea2fde577e0c48030ca620ad14020544`.
The previously trusted native executor `418054187812fcd21d275d172081b2cc7ef10eaa`
does not contain this capability. Keep its SDK/decoder pin separate. Parent must
independently review, qualify and admit a committed new native source revision,
then regenerate its runner registry. Do not edit an in-flight investigator profile.

Use Python 3.14 and unused, short, private output paths outside source checkouts.
The local selection manifest has `role: "discovery"`, `split_receipt_sha256`, and
`samples`. Each sample has `role: "discovery"`, `recipe: "P03"` (or `P01`/`P04`),
absolute `path`, and `sha256`. Parent must authenticate the original selection
receipt and recipe lineage before controller binding. A declaration alone does
not authenticate eligibility. Reuse retained discovery files; exclude sealed cases.

```sh
python re/automation/Acceptance/SketchIdentity/Prepare.py \
  --manifest /private/Discovery.json --revision FULL_NEW_NATIVE_REVISION \
  --resource application:solidworks:catalogue --output /private/NewIdentityPlan
```

Preparation never launches CAD or mutates a controller. It writes `Request.json`,
`Bindings.json`, `Job.json`, and `SourceReceipt.json`. `ReadSolidPins` binds the
complete native source set, including this registration. The job binds request and
registration digests, source revision and existing shared oracle resource.

## Parent-only dispatch

Use a separately prepared run/store with the existing authoring configuration,
controller and supervisor. Never modify the original overnight ledger or reset
OwnerTrace. `AddSolidRunners` registers `capture.sketch-identity.solidworks` in the
existing `authoring-solidworks` pool. Preserve its one-session limit, resource
capacity one, owner token, native profile environment and pause/deadline controls.
Host `verification_mode` must be `fresh_process`, with no desktop workers or
routine queue and `phase_seconds` at most 600.

Prepare the isolated supervisor from the admitted native source and trusted host:

```sh
python re/automation/Acceptance/SketchIdentity/Configure.py \
  --host /private/TrustedFreshHost.json --revision FULL_NEW_NATIVE_REVISION \
  --output /private/NewRun
```

This calls the existing authoring configuration builder, never a native launcher.
It does not initialize or alter the original controller. After parent authenticates
selection, initialize and bind only this new store:

```sh
python re/automation/Controller.py --store /private/NewRun/Store init --max-running 1
python re/automation/Controller.py --store /private/NewRun/Store bind-batch /private/NewIdentityPlan/Bindings.json
python re/automation/Controller.py --store /private/NewRun/Store submit /private/NewIdentityPlan/Job.json
python re/automation/Supervisor.py --config /private/NewRun/Supervisor.json run --idle-seconds 30
```

Dispatch through the supervisor only. The worker checks session fingerprint,
immutable input bindings, registration/source pins, source bytes, host/session
ownership, pool pause and stop deadline. Copies remain in durable `NativeAttempts`.
`RunSolidPhase` supplies the bounded Windows process group. The canonical native
launcher supplies the oracle mutex, exact registered build check, PID/lifetime/ROT
attachment, shutdown protocol and native/owner receipts. Batch/routine modes refuse.

Initial dispatch: **one retained P03 discovery input, one process, one attempt**.
The bound is 600 native seconds and 900 job seconds. Inspect control measurements,
API gaps, identity roster and normal shutdown before admitting an independent
repeat. Stop on failure, forced cleanup, changed source or ownership uncertainty.
Retain failures; do not recapture or spend model calls to replace an API gap.

## Evidence boundary

Native API readback is independent of Kit decoding and its binder. It records
point/segment ID pairs scoped by sketch/type, direct line endpoints and relation
operands, contour segments, region edges, selected extrusion contours/regions,
feature parents and native parameter names/roles. Empty explicit contour selection
does not identify an archive region. Unavailable persistent references retain an
explicit API gap. Token bytes, coordinates and list positions never establish
identity. Relation display dimensions provide a direct native parameter join when
the API returns one; absent display dimensions remain explicit. Non-displayed
parameters, cross-save stability and archive correspondence remain unqualified.
[Creation-order authoring](CreationOrder/README.md) now has a separate executable
registration and remains natively unqualified. Shared/coincident-entity, origin
and extended handle controls remain deferred, without success stubs.

The separate Python verifier requires quantitative healthy controls with unchanged
control hash, matching native/owner PID, normal exit, no forced cleanup, unchanged
source hashes and exact sample roster. Typed point/segment IDs must be unique in
their domains; line endpoints and contour segments must belong to their native
rosters. Missing membership refuses inventory publication, without coordinate repair.
A completed result means **inventory only**.
`native_to_archive_bijection` stays false; `native_acceptance` stays `not_established`.

Raw CAD, inventories, tokens, private paths and logs stay local. Controller artifacts
are private local research artifacts, not model input. The investigator capture
tool does not automatically ingest this result kind. Parent may export only
permitted sanitized typed facts through the existing privacy boundary after review.
Never send raw values or persistent tokens to cloud models. Current model charges
are owned by the parent's verified live investigator; no total is asserted here.

## Authority and checks

The full collector source set compiled against the registered 34.4.1.1011 interop,
without native execution. Installed exact-build type metadata supplied signatures.
Official [point ID documentation](https://help.solidworks.com/2026/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISketchPoint~GetID.html)
defines the sketch/type domains. Official
[extrusion contour documentation](https://help.solidworks.com/2016/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IExtrudeFeatureData2~Contours.html)
describes the contour/region union. Other current web routes were empty/unavailable;
compile/type evidence does not establish native runtime behavior.

Process tests in `tests/Research/SketchPromotion/` cover preparation, real controller
intake and protocol refusal without CAD, using the existing full-suite collector,
merge-queue shard planner and completeness report. Native qualification, current-head
hosted CI, actual configured approval and queue acceptance remain separate gates.
[ProcessProof.json](ProcessProof.json) records two passing planned process cases
in 26.87 seconds at `c0c14b2d47ac785491e5058c08ece91737170b2b` and the separate
compile/source inspection evidence. It does not establish native runtime behavior.
