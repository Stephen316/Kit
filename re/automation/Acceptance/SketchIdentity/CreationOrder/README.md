# Independent creation-order controls

Task `A08c-SketchCreationOrder` adds an executable authoring recipe, not an identity rule.
Parent owns all native dispatch. No CAD was authored or opened during implementation.
PR #547 at `fe1ac390845b1b192a026cd4dcf6b73e62f410e2` is the minimal native base.
The parent's two healthy retained P03 inventory processes are separate evidence.
Another task owns their offline archive binding. This recipe does not duplicate it.

## Recipe and evidence scope

Each member starts with `INewDocument2`, never an input CAD file or donor template document.
The existing application stock new-part template supplies the research document defaults only.
No production writer, decoder or semantic guard changes.

Both members create a Front-plane rectangle at (13,17) mm, width 41 mm,
height 23 mm, with a positive 12 mm blind boss. Expected volume is 11316 mm³.
Expected center of mass is (33.5,28.5,6) mm. These are intended values, not measurements.

Logical edge labels describe the intended loop: bottom 0, right 1, top 2, left 3.
A creates `[0,1,2,3]`. B creates `[2,0,3,1]`.
`--reverse-second` reverses each B line's start/end arguments.
That option varies two factors and cannot isolate a creation-order effect.
The default varies order alone. Reversal has compile evidence only until parent measures it.

`AddToDB` avoids inferred relations during line creation.
After restoring normal mode, direct returned line endpoints supply four explicit coincidence selections.
Two horizontal relations, two vertical relations and one fixed offset corner complete the intended relation inventory.
The existing dimension APIs add driving width, height and boss depth.
The fully defined sketch guard and native rebuild must pass before saving.

Point scope is the eight endpoint references returned while authoring four lines.
The final point roster and any endpoint merging are measured independently.
There are no independently created sketch points in this recipe.
Coincidence closes adjacent lines only. Shared-versus-distinct coincident controls remain deferred.
The offset fixed corner does not exercise origin identity or origin constraints.
Extended handles, other curves/planes and archive correspondence remain deferred.

Each saved part is closed and reopened read-only in the same owned process.
The existing `IdentityDocument` collector inventories those newly authored outputs.
The report keeps `planned_sequence`, `author_returned_identity` and reopened `identity` separate.
Logical labels, coordinates and call positions never identify an archive entity.
No ID equality across saves or between A and B is assumed.
Native relation types and dimension values must match the declared inventory exactly.
If the native solver merges endpoints or changes the relation roster, retain the failure.
Do not repair it with coordinate matching or relax the verifier.

## Parent-only preparation and dispatch

Use Python 3.14 and the final committed source revision after independent review.
Choose fresh short private paths outside every checkout.

```sh
python re/automation/Acceptance/SketchIdentity/CreationOrder/Prepare.py \
  --revision FULL_REVIEWED_NATIVE_REVISION \
  --resource application:solidworks:catalogue --output /private/NewOrderPlan
python re/automation/Acceptance/SketchIdentity/Configure.py \
  --host /private/TrustedFreshHost.json --revision FULL_REVIEWED_NATIVE_REVISION \
  --output /private/NewOrderRun
python re/automation/Controller.py --store /private/NewOrderRun/Store init --max-running 1
python re/automation/Controller.py --store /private/NewOrderRun/Store bind-batch /private/NewOrderPlan/Bindings.json
python re/automation/Controller.py --store /private/NewOrderRun/Store submit /private/NewOrderPlan/Job.json
python re/automation/Supervisor.py --config /private/NewOrderRun/Supervisor.json run --idle-seconds 30
```

Preparation writes request, job, binding and source receipts without executing native code.
The request contains no retained discovery inputs and cannot select a held-out input.
The existing configuration builder registers the new job in `authoring-solidworks`.
Its single session, shared application resource, ownership checks and pause/deadline guards remain mandatory.
The worker reuses the `sketch-identity` native phase and its one-startup, zero-exit-code gates.
Only the separate job kind admits authoring. The retained-discovery job continues to refuse author requests.
Both members share one process between quantitative healthy controls.
There is one attempt, 600 native seconds and 900 job seconds maximum.
An independent process per member remains deferred and must not be inferred from this pair.

`CreationOrderA.SLDPRT` and `CreationOrderB.SLDPRT` remain in the durable local `NativeAttempts` directory.
The worker retains their final hashes in the inventory artifact and verifies the files after closure.
Each part receives a local `.manifest.json` sidecar with generator revision, intended calls,
application build, measurements, inventory and bracketing controls.
Raw CAD, inventories, private paths, opaque tokens and logs stay local.
No source campaign, original ledger, model charge, or exhausted 24-action OwnerTrace state is changed.
The historical 174+ charges remain retained history; the parent's live ledger owns the current total.
Do not delete outputs, reset ledgers or merge any PR.

## Qualification and checks

The installed exact-build interop 34.4.1.1011 supplies signatures for `CreateLine`,
`AddToDB`, `SketchAddConstraints` and direct line endpoint methods.
Installed `swConstraintType_e` defines distance 1, horizontal 4, vertical 5, coincident 9 and fixed 17.
Installed `swDimensionDrivenState_e` defines driving state 2.
The complete native source compiles without launching CAD.
Current help routes returned an empty shell or an error. The official
[CreateLine reference](https://help.solidworks.com/2021/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchManager~CreateLine.html)
documents endpoint arguments and `AddToDB` inference suppression.
The official [constraint reference](https://help.solidworks.com/2022/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.imodeldoc2~sketchaddconstraints.html)
documents selected-entity constraints. Exact-build compilation does not prove solver behavior.

`tests/Research/SketchPromotion/CreationOrderTests.py` uses real preparation,
configuration, controller and independent verifier processes. It never invokes a native runner.
Run it through the existing full-suite collector, shard planner and completeness report.
Fixtures contain explicitly non-CAD bytes and establish protocol behavior only.
Native source admission compares working bytes against committed blobs.
Use explicit LF when writing new task-owned JSON proof files on Windows.
The first final-packet preparation correctly refused one CRLF proof file after Git committed LF.
Only that new task-owned proof serialization was normalized; no historical receipt or native bytes changed.
See the existing [text-normalization gotcha](../../../../../Documentation/Gotchas/Research/Workers/Verification/GitTextNormalizationChangesReceiptHashes.md).
Parent must independently review source, admit its pins and run the bounded native probe.
Native qualification, archive bijection, configured approval, hosted CI and queue acceptance remain pending.
