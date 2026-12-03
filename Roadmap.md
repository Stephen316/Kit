# Conversion SDK completion roadmap

Kit has working SDK infrastructure and qualified format subsets.
It does not yet provide complete editable conversion across its intended CAD families.
The next product milestone is a measured, editable SOLIDWORKS ↔ Fusion conversion through the public SDK.

Use the [conversion backlog](Documentation/Maintenance/ConversionBacklog.md) for task IDs, ownership, dependencies, open PRs and completion evidence.

Use [repository planning](Documentation/Planning/README.md) for the scheduled scope
board, dependency Gantt, complete recorded feature inventory and agent claims.
Forecast investigation windows do not replace the acceptance criteria below.
That register is the entry point for available work.
[PR #158](https://github.com/TryUniCAD/Kit/pull/158) supersedes PR #94 and maintains the research step register.
Read the linked PR and its current head before claiming a task.

## Current position

This snapshot describes main `1619f00bf532caad262d1557bd69281179e5c497`, inspected on 2026-11-27.
The [support matrix](Documentation/Reference/Operations/SupportMatrix.md) records file types, version gaps and directional evidence.
Open PR work is listed separately in the backlog.
The previous 22/100 estimate is retired because it counted historical capabilities that no longer describe the production adapter.
No replacement percentage is claimed without a complete acceptance matrix.

| Family                  | Production position at this revision                                                                                                      | Remaining product requirement                                                                       |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| SOLIDWORKS              | Part and assembly reader. The bounded part writer supports a Front-plane line-loop blind boss with matching offline measurement evidence. | Broader generative writing, semantic reads and qualified editable routes.                           |
| Fusion                  | Public reader and writer for qualified parameter, circle, rectangle, cylinder, cuboid and frustum graphs.                                 | General portable feature graphs, broader schemas, configurations and qualified cross-format routes. |
| FreeCAD                 | Archive reader and writer with geometry, feature and assembly paths.                                                                      | Per-version semantic coverage and measured acceptance for each claimed conversion direction.        |
| CATIA V5                | Part/product adapter with bounded native interpretation and preservation paths.                                                           | Complete geometry, parametric history and independently measured native conversion.                 |
| NX                      | No production adapter on this main revision. Historical PR #115 is closed without merge.                                                  | Qualified semantic reads and independent editable writing.                                          |
| Creo                    | No production adapter on this main revision. Historical PR #117 is closed without merge.                                                  | Qualified semantic reads and independent editable writing.                                          |
| Rhino                   | No production adapter on this main revision.                                                                                              | Format/version contract, reader, writer and target acceptance.                                      |
| AutoCAD                 | No standalone production adapter on this main revision. Fusion drawing codecs are a separate bounded path.                                | Format/version contract, neutral drawing model and qualified standalone routes.                     |
| Kit JSON and shared SDK | Neutral model, serialization, discovery, conversion API, CLI and packaging exist.                                                         | Complete route evidence, operational hardening, user evaluation and release qualification.          |

The bounded [Fusion offset-start reader](Documentation/Changes/Fusion/Readers/FusionOffsetStartReader.md) extends strict SDK and CLI inspection to untapered XY circular two-sided NewBody extrusions with signed start placement.
Its five owned parameter roles and saved solid must agree with the existing native identity and geometry proofs.
The document remains read-only; native writing and editable target acceptance retain their existing gates.

Registration, same-format reconstruction and retained native bytes do not establish cross-format editability.
See [format selection](Documentation/Tasks/SelectFormat.md) and the [Fusion public contract](Documentation/Changes/Fusion/Adapter/FusionPublicAdapter.md).
The [measured SOLIDWORKS part requirements](Documentation/Changes/Solidworks/Construction/SolidworksMeasuredPartPublication.md) define the writer's supported geometry and measurement gate.

[PR #397](https://github.com/TryUniCAD/Kit/pull/397) adds bounded reversed cold-part reading and generative candidate preparation.
Its exact native publication gate remains enforced; new reversed native acceptance is unavailable while the CAD API is down.
The subsequent measured cold-part CLI parity fix reaches the already-qualified SDK route for exact regenerated source/output pairs; it adds no new native qualification.
Fusion independent-side geometry comparisons remain separate from complete strict projection and writer acceptance.
The subsequent independent draft reader adds bounded strict SDK/CLI inspection after full live/snapshot and parameter validation.
Its source-qualified principal XZ extension preserves measured world placement and the separate local sketch sheet.
Its read-only output remains outside native writer and cross-format acceptance.
The circular top-rim fillet extension adds strict SDK/CLI source inspection, explicit radius/weight/edge bindings and exact analytic geometry; native fillet output and target acceptance remain unqualified.
These pending changes do not close M2 or establish full decoded-feature conversion support.

## Destination

A fully functional release covers all nine CAD families above through one documented public SDK and CLI.
Every claimed input type, vendor version, feature family and conversion direction has explicit scope and acceptance evidence.
The release matrix must identify unsupported combinations before a conversion starts.
An unsupported route remains unfinished roadmap work and fails explicitly at runtime.

Each supported route must meet every [CAD success criterion](Documentation/Reference/Operations/CadSuccessCriteria.md).
Conversion uses no CAD runtime or donor data.
It preserves geometry, editable history, sketches, dimensions, constraints, expressions, materials and applicable assembly, configuration and drawing semantics.
Target applications must open, rebuild and measure the output correctly.
Independent driving edits, restoration, save and fresh-process reopen must pass on held-out inputs.
Source and target controls must bracket the measurements.

The release also needs reproducible installation, bounded resource use, secure file handling and clear failure reports.
Documentation and CLI tasks must be evaluated by their intended users.
Completion concerns a published version matrix, not every future vendor release.
Choosing that matrix is backlog task B01, not permission to discard required source information.

## Ordered milestones

| Milestone                                 | Work and dependencies                                                                                                | Evidence required to finish                                                                                                               |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| M0: establish the baseline                | B01 records file types, versions, features, fixtures and directional routes. Maintain this roadmap and PR ownership. | Every family and intended route has a supported, unsupported or unverified entry with evidence and an owner.                              |
| M1: qualify the first paired designs      | B02 qualifies the paired designs using independent source evidence on PR #158.                                       | Qualified initial sketches, bosses and cuts preserve every required relation. Reserved holdouts remain independent.                       |
| M2: deliver the first editable conversion | B03–B05 compare graphs, prove field rules, build portable writers and validate both directions.                      | SOLIDWORKS → neutral → Fusion and Fusion → neutral → SOLIDWORKS pass the public SDK and all applicable CAD criteria.                      |
| M3: cover ordinary part histories         | B06 expands sketches, references, operations, geometry and historical schemas. Integrate B08's existing format work. | Each feature/version extension has held-out, editable target acceptance. No required native semantics remain opaque on a supported route. |
| M4: cover complete documents              | B07 adds assemblies, mates, configurations, external references and drawings.                                        | Component resolution, placements, constraints, variants, dimensions and model links survive conversion and edits.                         |
| M5: complete all intended families        | B09 extends qualified readers and writers to every family. B12 closes the directional route matrix.                  | Every promised route and version passes full preservation and independent target acceptance, including failure cases.                     |
| M6: qualify the release                   | B10, B11, B13 and B14 complete user evaluation, packaging, security and operational evidence.                        | Published support matrix, reproducible release, passing required CI/reviews and merge-group acceptance.                                   |

M0 and user-facing improvements can proceed alongside the conversion critical path.
Each broader format can advance when its own prerequisites are available.
M5 still depends on complete-document acceptance for every promised route.
Do not delay narrow qualified releases until every family is complete.
Label each release with its actual supported matrix and remaining roadmap gaps.

## Next action

Continue **B02** using the [step register on PR #158](https://github.com/TryUniCAD/Kit/blob/8509332301a665bf0e618f00089e185c8c3c7cd3/Documentation/Reference/Research/AutomationSteps.md).
PR #94 reported native Fusion observations for P01–P04.
The bounded [rim-fillet snapshot transport repair](Documentation/Changes/Fusion/Serialization/FusionNarrowSnapshotTransport.md) has typed/native evidence on PR #301; neutral fillet projection and editable cross-format conversion remain unfinished.

Check those observations against the pinned source captures before accepting them as independent evidence for A02d.
Use the accepted evidence to qualify the sketches, bosses and cuts in A04c and A05c before comparing graphs in A06.
Keep P05 reserved for independent validation.

The independent **B01 support-matrix audit** is active on `feat/project-next-steps-20261127`.
Its [matrix](Documentation/Reference/Operations/SupportMatrix.md) preserves missing native and version evidence explicitly.
It must reuse current adapter facts and PR ownership rather than create a second research plan.

## Maintenance

Update the backlog whenever a task is claimed, changes scope, becomes blocked, opens a PR or gains completion evidence.
Update this roadmap when a milestone or the production support boundary changes.
Keep implementation status in its owning register and link it here.
An open PR, successful decode, green PR check or application screenshot alone never completes a conversion milestone.
Follow [AGENTS.md](AGENTS.md) and the [documentation review procedure](Documentation/Maintenance/Review.md).
