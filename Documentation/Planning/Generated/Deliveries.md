# Open delivery collision inventory

Observed 2026-12-14; contacts are PR authors, not inferred owners. Refresh live head/base/checks before starting work.

| PR | Scope | Contact | Head → base |
| --- | --- | --- | --- |
| [#643](https://github.com/TryUniCAD/Kit/pull/643) | feat: resolve measured SOLIDWORKS decoder failures automatically | Stephen316 | codex/auto-resolve → codex/adaptive-controls |
| [#650](https://github.com/TryUniCAD/Kit/pull/650) | feat: gate decoder rules on frozen disjoint native evidence | Stephen316 | codex/sw-disjoint-validation → codex/auto-resolve (stack parent #643) |
| [#94](https://github.com/TryUniCAD/Kit/pull/94) | Superseded by #158: feat: add deterministic CAD research readers and worker orchestration | Stephen316 | docs/automation-plan → main |
| [#120](https://github.com/TryUniCAD/Kit/pull/120) | chore: publish decode evidence and remove retired branding | Stephen316 | codex/verified-solidworks-decodes → main |
| [#121](https://github.com/TryUniCAD/Kit/pull/121) | feat(solidworks): build generative archives and native construction research | odinglyn0 | codex/solidworks-2026-native → main |
| [#158](https://github.com/TryUniCAD/Kit/pull/158) | feat(research): automate deterministic CAD decoding and evidence | jdharcourt | feat/pr94-automation-only-20261117 → main |
| [#169](https://github.com/TryUniCAD/Kit/pull/169) | Score how completely both readers decode the pinned corpus | Stephen316 | codex/read-scoreboard → main |
| [#200](https://github.com/TryUniCAD/Kit/pull/200) | Read bounded SOLIDWORKS configuration master bridge | odinglyn0 | codex/solidworks-config-direct-owner → main |
| [#225](https://github.com/TryUniCAD/Kit/pull/225) | Model the bounded SOLIDWORKS configuration sheet metal master | odinglyn0 | codex/solidworks-config-sheet-metal → main |
| [#232](https://github.com/TryUniCAD/Kit/pull/232) | feat(solidworks): read bounded part material visuals | odinglyn0 | codex/solidworks-part-visual-member → main |
| [#236](https://github.com/TryUniCAD/Kit/pull/236) | Write receipt-gated native SOLIDWORKS assemblies | odinglyn0 | codex/solidworks-nested-assembly-delivery → main |
| [#237](https://github.com/TryUniCAD/Kit/pull/237) | feat(solidworks): publish measured native full ellipse bosses | odinglyn0 | codex/solidworks-ellipse-delivery → main |
| [#238](https://github.com/TryUniCAD/Kit/pull/238) | Write and round-trip measured SOLIDWORKS 2026 Standard sweeps | odinglyn0 | codex/solidworks-sweep-main-delivery → main |
| [#239](https://github.com/TryUniCAD/Kit/pull/239) | Write measured SOLIDWORKS 2026 circular blind bosses | odinglyn0 | codex/solidworks-circle-measured-main → main |
| [#240](https://github.com/TryUniCAD/Kit/pull/240) | Write and read measured SOLIDWORKS 2026 distance chamfers | odinglyn0 | codex/solidworks-measured-distance-chamfer → main |
| [#242](https://github.com/TryUniCAD/Kit/pull/242) | Write the measured SOLIDWORKS planar mate assembly | odinglyn0 | codex/solidworks-measured-planar-mates → codex/solidworks-nested-assembly-delivery (stack parent #236) |
| [#243](https://github.com/TryUniCAD/Kit/pull/243) | Write editable SOLIDWORKS 2026 local linear patterns | odinglyn0 | codex/solidworks-measured-linear-pattern → main |
| [#244](https://github.com/TryUniCAD/Kit/pull/244) | feat(solidworks): publish measured principal revolutions | odinglyn0 | codex/solidworks-measured-principal-revolve → main |
| [#245](https://github.com/TryUniCAD/Kit/pull/245) | feat(solidworks): recover measured native-saved sweep history | odinglyn0 | codex/solidworks-saved-sweep-read → codex/solidworks-sweep-main-delivery (stack parent #238) |
| [#246](https://github.com/TryUniCAD/Kit/pull/246) | feat(solidworks): publish the measured intact freecad box | odinglyn0 | codex/solidworks-measured-fcstd-box → main |
| [#247](https://github.com/TryUniCAD/Kit/pull/247) | feat(solidworks): publish six measured thin revolutions | odinglyn0 | codex/solidworks-measured-thin-revolve → codex/solidworks-measured-principal-revolve (stack parent #244) |
| [#248](https://github.com/TryUniCAD/Kit/pull/248) | feat(solidworks): publish measured revolve end modes | odinglyn0 | codex/solidworks-measured-revolve-ends → codex/solidworks-measured-principal-revolve (stack parent #244) |
| [#249](https://github.com/TryUniCAD/Kit/pull/249) | feat(solidworks): publish the measured selected stock cut | odinglyn0 | codex/solidworks-measured-two-stock-circle → codex/solidworks-circle-measured-main (stack parent #239) |
| [#250](https://github.com/TryUniCAD/Kit/pull/250) | Measure and seal native SOLIDWORKS open-shell sources | odinglyn0 | codex/solidworks-shell-source-evidence → main |
| [#252](https://github.com/TryUniCAD/Kit/pull/252) | Construct SOLIDWORKS open-shell candidates from neutral models | odinglyn0 | codex/solidworks-open-shell-construction → codex/solidworks-measured-distance-chamfer (stack parent #240) |
| [#254](https://github.com/TryUniCAD/Kit/pull/254) | Publish the measured SOLIDWORKS rectangular geometry fallback | odinglyn0 | codex/solidworks-measured-local-import → main |
| [#255](https://github.com/TryUniCAD/Kit/pull/255) | Read saved SOLIDWORKS 2026 inward open shells through the strict adapter | odinglyn0 | codex/solidworks-open-shell-typed-read → codex/solidworks-measured-distance-chamfer (stack parent #240) |
| [#256](https://github.com/TryUniCAD/Kit/pull/256) | Read attached SOLIDWORKS radius children through the strict adapter | odinglyn0 | codex/solidworks-attached-radius-child → codex/solidworks-circle-measured-main (stack parent #239) |
| [#257](https://github.com/TryUniCAD/Kit/pull/257) | Prove exact retained rollback for saved SOLIDWORKS open shells | odinglyn0 | codex/solidworks-open-shell-rollback → codex/solidworks-open-shell-typed-read (stack parent #255) |
| [#258](https://github.com/TryUniCAD/Kit/pull/258) | Write the measured native SOLIDWORKS width-to-depth equation | odinglyn0 | codex/solidworks-measured-width-depth → main |
| [#259](https://github.com/TryUniCAD/Kit/pull/259) | Publish the measured SOLIDWORKS concave local solid | odinglyn0 | codex/solidworks-measured-concave-import → codex/solidworks-measured-local-import (stack parent #254) |
| [#260](https://github.com/TryUniCAD/Kit/pull/260) | Read assigned SOLIDWORKS part materials | odinglyn0 | codex/solidworks-sdk-assigned-material → main |
| [#261](https://github.com/TryUniCAD/Kit/pull/261) | Read cold rotated SOLIDWORKS mate groups | odinglyn0 | codex/solidworks-measured-rotated-mates → codex/solidworks-measured-planar-mates (stack parent #242) |
| [#262](https://github.com/TryUniCAD/Kit/pull/262) | Read cold SOLIDWORKS inward open shells | odinglyn0 | codex/solidworks-cold-open-shell-read → codex/solidworks-open-shell-typed-read (stack parent #255) |
| [#296](https://github.com/TryUniCAD/Kit/pull/296) | docs: plan deterministic SOLIDWORKS reader and writer delivery | Stephen316 | docs/solidworks-reader-writer-plan → main |
| [#299](https://github.com/TryUniCAD/Kit/pull/299) | feat(fusion): read saved fixed-corner cuboids | Stephen316 | codex/fusion-saved-cuboid-roundtrip → main |
| [#301](https://github.com/TryUniCAD/Kit/pull/301) | fix(fusion): preserve narrow snapshots with native rim fillet packs | jdharcourt | feat/native-conversion-campaign-20261125 → main |
| [#303](https://github.com/TryUniCAD/Kit/pull/303) | feat(research): record Fusion saved-cuboid writer evidence | Stephen316 | codex/fusion-saved-cuboid-writer → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#307](https://github.com/TryUniCAD/Kit/pull/307) | feat(research): generate source-free Fusion cuboid candidates | Stephen316 | codex/fusion-saved-cuboid-generation → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#313](https://github.com/TryUniCAD/Kit/pull/313) | fix(fusion): validate saved cuboid snapshot ownership | Stephen316 | codex/fusion-saved-cuboid-snapshot-ownership → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#314](https://github.com/TryUniCAD/Kit/pull/314) | feat(research): prepare ordered P03 constrained Boss intent | Stephen316 | codex/p03-constrained-boss-intent → main |
| [#318](https://github.com/TryUniCAD/Kit/pull/318) | feat(research): generate independent Fusion cuboid snapshots | Stephen316 | codex/fusion-generated-snapshot → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#325](https://github.com/TryUniCAD/Kit/pull/325) | feat(research): generate source-bound P03 constrained Boss candidates | Stephen316 | codex/p03-constrained-boss-candidate → main |
| [#326](https://github.com/TryUniCAD/Kit/pull/326) | feat(research): preserve saved Fusion cuboid parameter bindings | Stephen316 | codex/fusion-saved-parameter-bindings → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#327](https://github.com/TryUniCAD/Kit/pull/327) | feat(research): preserve saved Fusion named cameras | Stephen316 | codex/fusion-saved-named-cameras → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#328](https://github.com/TryUniCAD/Kit/pull/328) | docs(research): record independent P03 Boss SDK readback | Stephen316 | codex/p03-independent-sdk-readback → codex/p03-constrained-boss-candidate (stack parent #325) |
| [#329](https://github.com/TryUniCAD/Kit/pull/329) | feat(research): observe source-bound Boss direction ownership | Stephen316 | codex/p03-direction-owner-evidence → codex/p03-constrained-boss-candidate (stack parent #325) |
| [#330](https://github.com/TryUniCAD/Kit/pull/330) | fix(research): preserve P03 keyword dimension order | Stephen316 | codex/sw-p03-dimension-keyword-order → codex/p03-constrained-boss-candidate (stack parent #325) |
| [#331](https://github.com/TryUniCAD/Kit/pull/331) | feat(research): regenerate empty Fusion configuration envelope | Stephen316 | codex/fusion-saved-config-envelope → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#333](https://github.com/TryUniCAD/Kit/pull/333) | feat(research): generate authored Fusion material properties | Stephen316 | codex/fusion-saved-material-properties → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#335](https://github.com/TryUniCAD/Kit/pull/335) | docs(research): record pinned P03 public admission evidence | Stephen316 | codex/p03-public-admission-matrix → codex/p03-constrained-boss-candidate (stack parent #325) |
| [#336](https://github.com/TryUniCAD/Kit/pull/336) | fix(fusion): retain material resource folders in public JSON | Stephen316 | codex/fusion-material-folder-json → main |
| [#337](https://github.com/TryUniCAD/Kit/pull/337) | feat(research): generate distinct Fusion material appearances | Stephen316 | codex/fusion-distinct-material-appearances → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#338](https://github.com/TryUniCAD/Kit/pull/338) | docs(research): record constrained P03 native lifecycle | Stephen316 | codex/sw-p03-native-lifecycle-evidence → codex/p03-constrained-boss-candidate (stack parent #325) |
| [#339](https://github.com/TryUniCAD/Kit/pull/339) | feat(research): replay the witnessed P03 Fusion Boss | Stephen316 | codex/p03-fusion-boss-request → codex/p03-constrained-boss-candidate (stack parent #325) |
| [#340](https://github.com/TryUniCAD/Kit/pull/340) | fix(solidworks): consolidate bounded partition decoding and owner research | Stephen316 | codex/sw-active-partition-vertex-read → main |
| [#341](https://github.com/TryUniCAD/Kit/pull/341) | feat(research): generate scoped Fusion Design texture placement | Stephen316 | codex/fusion-design-texture-placement → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#342](https://github.com/TryUniCAD/Kit/pull/342) | feat(research): seal the P03 Fusion Boss witness plan | Stephen316 | codex/p03-fusion-native-plan → codex/p03-constrained-boss-candidate (stack parent #325) |
| [#343](https://github.com/TryUniCAD/Kit/pull/343) | docs(research): trace saved SOLIDWORKS trimmed curve records | Stephen316 | codex/sw-p03-trimmed-carrier-boundary → codex/sw-active-partition-vertex-read (stack parent #340) |
| [#344](https://github.com/TryUniCAD/Kit/pull/344) | feat(research): author Fusion legacy property streams | Stephen316 | codex/fusion-legacy-appearance-descriptor → codex/fusion-saved-cuboid-roundtrip (stack parent #299) |
| [#345](https://github.com/TryUniCAD/Kit/pull/345) | docs(research): trace the complete saved SOLIDWORKS active owner graph | Stephen316 | codex/sw-p03-active-owner-boundary → codex/sw-p03-trimmed-carrier-boundary (stack parent #343) |
| [#348](https://github.com/TryUniCAD/Kit/pull/348) | fix(solidworks): recover attributed active partition geometry | Stephen316 | codex/sw-p03-attributed-active-brep → codex/sw-active-partition-vertex-read (stack parent #340) |
| [#364](https://github.com/TryUniCAD/Kit/pull/364) | test(supervisor): make CheckWindow wait for a memory sample and outlast slow passes | usehoplite[bot] | codex/supervisor-window-sampling → main |
| [#365](https://github.com/TryUniCAD/Kit/pull/365) | chore(deps-dev): bump ruff from 0.17.5 to 0.17.6 | dependabot[bot] | dependabot/uv/ruff-0.17.6 → main |
| [#366](https://github.com/TryUniCAD/Kit/pull/366) | feat(solidworks): prepare offline blind-boss milestone candidates and tests | usehoplite[bot] | hoplite/olynthos-8e5509c7 → main |
| [#367](https://github.com/TryUniCAD/Kit/pull/367) | docs(research): reconcile the automation register with merged PR 288 | usehoplite[bot] | codex/automation-register-pr288-status → main |
| [#368](https://github.com/TryUniCAD/Kit/pull/368) | docs(solidworks): add feature-family and version coverage table | usehoplite[bot] | codex/solidworks-family-version-coverage → main |
| [#369](https://github.com/TryUniCAD/Kit/pull/369) | docs(research): record SOLIDWORKS sketch dimension field search | usehoplite[bot] | codex/sketch-dimension-fields → main |
| [#370](https://github.com/TryUniCAD/Kit/pull/370) | docs(research): audit the November 25 capture-failure records | usehoplite[bot] | codex/nov25-capture-failures → main |
| [#371](https://github.com/TryUniCAD/Kit/pull/371) | docs(solidworks): admit the 2026 captured controls | usehoplite[bot] | codex/v2026-control-admission → main |
| [#372](https://github.com/TryUniCAD/Kit/pull/372) | docs(research): group committed SOLIDWORKS unresolved decodes | usehoplite[bot] | codex/nov25-unresolved-decodes → main |
| [#373](https://github.com/TryUniCAD/Kit/pull/373) | docs(research): SOLIDWORKS sketch circle and relation field candidates | usehoplite[bot] | codex/sketch-circle-relation-fields → main |
| [#374](https://github.com/TryUniCAD/Kit/pull/374) | docs(research): inventory SOLIDWORKS sketch streams | usehoplite[bot] | codex/sketch-stream-inventory → main |
| [#375](https://github.com/TryUniCAD/Kit/pull/375) | docs(planning): consolidate format and route support evidence | jdharcourt | feat/project-next-steps-20261127 → main |
| [#376](https://github.com/TryUniCAD/Kit/pull/376) | feat(cli): add focused format discovery and alias guidance | jdharcourt | feat/b10-cli-usability-20261127 → main |
| [#377](https://github.com/TryUniCAD/Kit/pull/377) | docs(guides): clarify first-use discovery and recovery | jdharcourt | feat/b11-documentation-usability-20261127 → main |
| [#378](https://github.com/TryUniCAD/Kit/pull/378) | docs(solidworks): identify unresolved feature definition evidence | usehoplite[bot] | offline/feature-definitions → main |
| [#379](https://github.com/TryUniCAD/Kit/pull/379) | test: verify solidworks analytic carriers offline | usehoplite[bot] | hoplite/solidworks-brep-carriers → main |
| [#380](https://github.com/TryUniCAD/Kit/pull/380) | Verify SOLIDWORKS sketch dimension record bindings | usehoplite[bot] | offline-sketch-dimension-records → main |
| [#381](https://github.com/TryUniCAD/Kit/pull/381) | fix(research): recover owned SOLIDWORKS capture sessions | usehoplite[bot] | codex/capture-resilience → main |
| [#382](https://github.com/TryUniCAD/Kit/pull/382) | feat(research): report offline timings and verify advisor opt-in | usehoplite[bot] | codex/offline-research-metrics → main |
| [#383](https://github.com/TryUniCAD/Kit/pull/383) | docs: audit solidworks later-phase coverage | usehoplite[bot] | hoplite/tegea-f1d4ae13--later-phases → main |
| [#384](https://github.com/TryUniCAD/Kit/pull/384) | refactor(solidworks): share proven archive field rules | usehoplite[bot] | codex/sw-header-bounds → main |
| [#385](https://github.com/TryUniCAD/Kit/pull/385) | fix(ci): fail queue CI Agg as soon as a candidate job fails | usehoplite[bot] | hoplite/sybaris-29ba7c65 → main |
| [#386](https://github.com/TryUniCAD/Kit/pull/386) | fix(ci): activate enterprise runtime planning independently of batching | usehoplite[bot] | codex/enterprise-runtime-activation → main |
| [#387](https://github.com/TryUniCAD/Kit/pull/387) | fix(ci): poll queue candidates conditionally from startup | usehoplite[bot] | codex/queue-early-poll → main |
| [#388](https://github.com/TryUniCAD/Kit/pull/388) | perf(ci): run redundant queue gates in parallel | usehoplite[bot] | codex/queue-gate-tail → main |
| [#389](https://github.com/TryUniCAD/Kit/pull/389) | perf(ci): select trusted phases inside light check jobs | usehoplite[bot] | codex/pr-inline-phase → main |
| [#390](https://github.com/TryUniCAD/Kit/pull/390) | perf(ci): cancel superseded breaking label runs | usehoplite[bot] | codex/pr-label-supersession → main |
| [#391](https://github.com/TryUniCAD/Kit/pull/391) | fix(tests): cache Windows fixture assembly across processes | usehoplite[bot] | codex/windows-fixture-cache → main |
| [#392](https://github.com/TryUniCAD/Kit/pull/392) | feat(planning): add scheduled scope board and organization project | jdharcourt | feat/project-todo-review-20261127 → main |
| [#393](https://github.com/TryUniCAD/Kit/pull/393) | feat(research): record unequal construction-axis Fusion revolutions | jdharcourt | feat/fusion-unequal-revolve-20261127 → main |
| [#394](https://github.com/TryUniCAD/Kit/pull/394) | feat(research): record independent two-sided Fusion drafts | jdharcourt | feat/fusion-two-sided-draft-20261127 → main |
| [#395](https://github.com/TryUniCAD/Kit/pull/395) | feat(research): decode signed offset starts on unequal two-sided extrusions | jdharcourt | feat/fusion-offset-start-20261127 → main |
| [#396](https://github.com/TryUniCAD/Kit/pull/396) | feat(fusion): read owned offset-start circular extrusions through sdk and cli | jdharcourt | feat/fusion-offset-sdk-reader-20261127 → main |
| [#397](https://github.com/TryUniCAD/Kit/pull/397) | feat(cad): qualify Fusion draft and rim reads with measured CLI parity | jdharcourt | feat/decoded-cad-read-write-20261127 → main |
| [#398](https://github.com/TryUniCAD/Kit/pull/398) | docs(planning): publish completed project import receipts | jdharcourt | feat/planning-import-receipts-20261128 → main |
| [#399](https://github.com/TryUniCAD/Kit/pull/399) | feat(review): replace comment reviews with an account authenticated github app | jdharcourt | feat/codex-reviewer-20261128-setup → main |
| [#400](https://github.com/TryUniCAD/Kit/pull/400) | feat(review): pin review runtime and react to mention requests | jdharcourt | feat/reviewer-model-reactions-20261128 → main |
| [#401](https://github.com/TryUniCAD/Kit/pull/401) | test(review): temporary live JSON contract review fixture | jdharcourt | feat/reviewer-live-smoke-20261128 → main |
| [#402](https://github.com/TryUniCAD/Kit/pull/402) | fix(review): review each revision independently of approval readiness | jdharcourt | fix/reviewer-review-on-change-20261128 → main |
| [#403](https://github.com/TryUniCAD/Kit/pull/403) | fix(research): report provisional holdout selections | Stephen316 | codex/provisional-inference-survivor → main |
| [#404](https://github.com/TryUniCAD/Kit/pull/404) | fix(solidworks): honor assembly tessellation opt-out | Stephen316 | codex/solidworks-assembly-tessellation → main |
| [#405](https://github.com/TryUniCAD/Kit/pull/405) | fix(research): restore solidworks native verification dispatch | Stephen316 | codex/solidworks-native-com-accessors → main |
| [#406](https://github.com/TryUniCAD/Kit/pull/406) | fix(fusion): bind writer acceptance to exact native measurements | Stephen316 | codex/fusion-writer-native-measurement → main |
| [#407](https://github.com/TryUniCAD/Kit/pull/407) | fix(review): restore hosted TLS and responsive mention reactions | jdharcourt | fix/reviewer-hosted-runtime-20261128 → main |
| [#408](https://github.com/TryUniCAD/Kit/pull/408) | fix(review): verify planning coverage and clarify review reports | jdharcourt | fix/reviewer-live-acceptance-20261128 → main |
| [#409](https://github.com/TryUniCAD/Kit/pull/409) | fix(review): retain complete sources before redundant patches | Stephen316 | codex/review-complete-source-budget → main |
| [#410](https://github.com/TryUniCAD/Kit/pull/410) | feat(review): add free webhook dispatch and fast mention-only reviews | jdharcourt | feat/reviewer-inline-findings-20261128 → main |
| [#411](https://github.com/TryUniCAD/Kit/pull/411) | fix(review): clear runtime security findings blocking the merge queue | usehoplite[bot] | fix/review-runtime-scan-findings → main |
| [#412](https://github.com/TryUniCAD/Kit/pull/412) | fix(review): clear latent review-script CodeQL findings and aggregation fixture failure | usehoplite[bot] | fix/review-latent-codeql-aggregate → main |
| [#413](https://github.com/TryUniCAD/Kit/pull/413) | fix(review): repair queue acceptance and approval gates | jdharcourt | feat/reviewer-live-deployment-20261129 → main |
| [#416](https://github.com/TryUniCAD/Kit/pull/416) | fix: give reviewers complete immutable source access and verified caching | jdharcourt | fix/reviewer-complete-context-root-20261129 → main |
| [#417](https://github.com/TryUniCAD/Kit/pull/417) | fix(review): resume incomplete source reviews | jdharcourt | fix/reviewer-continuation-20261130-2 → main |
| [#418](https://github.com/TryUniCAD/Kit/pull/418) | chore(deps): bump actions/create-github-app-token from 2.2.2 to 3.4.0 | dependabot[bot] | dependabot/github_actions/actions/create-github-app-token-3.4.0 → main |
| [#419](https://github.com/TryUniCAD/Kit/pull/419) | chore(deps-dev): bump zizmor from 1.32.0 to 1.33.1 | dependabot[bot] | dependabot/uv/zizmor-1.33.1 → main |
| [#420](https://github.com/TryUniCAD/Kit/pull/420) | chore(deps-dev): bump types-pywin32 from 312.0.0.20261104 to 312.0.0.20261122 | dependabot[bot] | dependabot/uv/types-pywin32-312.0.0.20261122 → main |
| [#432](https://github.com/TryUniCAD/Kit/pull/432) | fix(review): pre-size cheap scoped assessments and finalize outcomes | jdharcourt | fix/review-budget-completion-20261130 → main |
| [#434](https://github.com/TryUniCAD/Kit/pull/434) | chore(deps-dev): bump checkov from 3.4.6 to 3.4.8 | dependabot[bot] | dependabot/uv/checkov-3.4.8 → main |
| [#435](https://github.com/TryUniCAD/Kit/pull/435) | fix(ci): keep the CycloneDX update compatible with queue scans | dependabot[bot] | dependabot/uv/cyclonedx-bom-9.0.0 → main |
| [#437](https://github.com/TryUniCAD/Kit/pull/437) | feat(research): consolidate reader and writer verification | Stephen316 | codex/swarm-shared-semantic-20261201 → main |
| [#438](https://github.com/TryUniCAD/Kit/pull/438) | docs: record reader writer swarm delivery | Stephen316 | codex/swarm-reader-writer-registers → main |
| [#439](https://github.com/TryUniCAD/Kit/pull/439) | fix: preserve directory conflicts during bundle overwrite | Stephen316 | codex/swarm-shared-sdk-cli-20261201 → main |
| [#440](https://github.com/TryUniCAD/Kit/pull/440) | feat(solidworks): preserve boss ownership and measured readback | Stephen316 | codex/swarm-sw-semantic-closure → main |
| [#441](https://github.com/TryUniCAD/Kit/pull/441) | feat(fusion): extend strict reads and publish qualified separate-finish spans | Stephen316 | codex/fusion-closure-20261201 → main |
| [#449](https://github.com/TryUniCAD/Kit/pull/449) | feat(cli): automate format runs, folder comparison and native verification hosts | Stephen316 | codex/automatic-kit-run → main |
| [#451](https://github.com/TryUniCAD/Kit/pull/451) | fix(deps-dev): bump checkov from 3.4.8 to 3.4.11 | dependabot[bot] | dependabot/uv/checkov-3.4.11 → main |
| [#457](https://github.com/TryUniCAD/Kit/pull/457) | feat(cli): automate format runs, folder comparison and native verification hosts | Stephen316 | codex/automatic-kit-run-upstream → main |
| [#459](https://github.com/TryUniCAD/Kit/pull/459) | fix(solidworks): preserve native feature and sketch semantics | Stephen316 | codex/solidworks-native-semantics → main |
| [#460](https://github.com/TryUniCAD/Kit/pull/460) | chore(research): publish offline decodes and semantic backlog | jdharcourt | feat/cad-decoding-campaign-20261203 → main |
| [#461](https://github.com/TryUniCAD/Kit/pull/461) | feat(research): keep one reader alive for the decode session | Stephen316 | codex/solidworks-resident-reader → main |
| [#462](https://github.com/TryUniCAD/Kit/pull/462) | feat(research): share resident reader across solidworks catalogue workers | Stephen316 | codex/solidworks-catalogue-resident → main |
| [#463](https://github.com/TryUniCAD/Kit/pull/463) | test(research): retain ten serial solidworks native outcomes | Stephen316 | codex/solidworks-ten-report-20261203 → main |
| [#464](https://github.com/TryUniCAD/Kit/pull/464) | fix(solidworks): preserve typed readback after native saved edits | Stephen316 | codex/solidworks-saved-edit-fix-20261203 → main |
| [#465](https://github.com/TryUniCAD/Kit/pull/465) | chore(research): verify merged decoder against 79-part baseline | jdharcourt | feat/offline-merged-decoder-replay-20261204 → main |
| [#466](https://github.com/TryUniCAD/Kit/pull/466) | feat(research): batch SOLIDWORKS builds and fresh saved-edit checks on one desktop | Stephen316 | codex/solidworks-reader-writer-batching → main |
| [#467](https://github.com/TryUniCAD/Kit/pull/467) | feat(ci): run CodeQL once on non-decoding PRs and retain queue gates | jdharcourt | feat/decoding-research-ci-20261204 → main |
| [#468](https://github.com/TryUniCAD/Kit/pull/468) | feat: run continuous SOLIDWORKS catalogue chunks through kit run | Stephen316 | codex/solidworks-run-batch → main |
| [#469](https://github.com/TryUniCAD/Kit/pull/469) | fix(solidworks): preserve midplane extrusion intent | Stephen316 | codex/solidworks-catalogue-gap-repair → main |
| [#470](https://github.com/TryUniCAD/Kit/pull/470) | feat: measure generated keyword native inventory | Stephen316 | codex/native-inventory-mismatch → main |
| [#471](https://github.com/TryUniCAD/Kit/pull/471) | fix(research): bind catalogue native source evidence | Stephen316 | codex/native-capture-evidence-binding → main |
| [#472](https://github.com/TryUniCAD/Kit/pull/472) | fix(solidworks): consume selected primary extrusion dimension | Stephen316 | codex/native-depth-mismatch → main |
| [#473](https://github.com/TryUniCAD/Kit/pull/473) | fix(research): enable native defaults for modern solidworks programmes | Stephen316 | codex/explicit-root-run-defaults → main |
| [#474](https://github.com/TryUniCAD/Kit/pull/474) | feat(research): schedule retained catalogue native groups | Stephen316 | codex/catalogue-native-batching → main |
| [#475](https://github.com/TryUniCAD/Kit/pull/475) | fix: retry failed catalogue groups without replaying successful captures | Stephen316 | codex/catalogue-group-recovery → main |
| [#476](https://github.com/TryUniCAD/Kit/pull/476) | Decode measured SolidWorks and Fusion feature semantics with native evidence | jdharcourt | feat/cad-semantic-decoding-20261204 → main |
| [#477](https://github.com/TryUniCAD/Kit/pull/477) | Repair owned CAD capture and controller recovery with PC compile evidence | jdharcourt | feat/cad-capture-controller-20261204 → main |
| [#478](https://github.com/TryUniCAD/Kit/pull/478) | fix: preserve solidworks phase failure diagnostics | Stephen316 | codex/catalogue-failure-diagnostics → main |
| [#479](https://github.com/TryUniCAD/Kit/pull/479) | feat(research): coordinate ready catalogue phase admission | Stephen316 | codex/catalogue-phase-coordination → main |
| [#480](https://github.com/TryUniCAD/Kit/pull/480) | feat(research): bound experimental learned catalogue commit margin | Stephen316 | codex/catalogue-commit-margin → main |
| [#481](https://github.com/TryUniCAD/Kit/pull/481) | Group fresh SOLIDWORKS reopens by desktop trial | Stephen316 | codex/trial-first-reopens → main |
| [#482](https://github.com/TryUniCAD/Kit/pull/482) | Cache unresolved catalogue stages and batch sealed reader replay | Stephen316 | codex/batched-failure-recovery → main |
| [#483](https://github.com/TryUniCAD/Kit/pull/483) | feat(research): resume catalogue captures from sealed groups | Stephen316 | codex/trial-group-checkpoints → main |
| [#484](https://github.com/TryUniCAD/Kit/pull/484) | feat(research): replay retained SOLIDWORKS catalogue archives offline | Stephen316 | codex/catalogue-offline-replay → main |
| [#485](https://github.com/TryUniCAD/Kit/pull/485) | perf(research): reuse native edge measurements and pinned writer decodes | Stephen316 | codex/trial-measurement-reuse → main |
| [#486](https://github.com/TryUniCAD/Kit/pull/486) | fix(cli): route desktop trials before catalogue preset defaults | Stephen316 | codex/trial-desktop-handoff → main |
| [#487](https://github.com/TryUniCAD/Kit/pull/487) | fix(research): wait safely for catalogue oracle ownership | Stephen316 | codex/catalogue-oracle-wait → main |
| [#488](https://github.com/TryUniCAD/Kit/pull/488) | fix(research): apply catalogue retry backoff | Stephen316 | codex/catalogue-retry-backoff → main |
| [#489](https://github.com/TryUniCAD/Kit/pull/489) | fix(research): preserve native build failures through document cleanup | Stephen316 | codex/catalogue-primary-failure → main |
| [#490](https://github.com/TryUniCAD/Kit/pull/490) | fix(research): serialize shared native open telemetry | Stephen316 | codex/catalogue-open-telemetry → main |
| [#491](https://github.com/TryUniCAD/Kit/pull/491) | fix(research): distinguish reserved recipe capture modes | Stephen316 | codex/catalogue-semantic-clusters → main |
| [#492](https://github.com/TryUniCAD/Kit/pull/492) | feat(research): add bounded constant-radius fillet authoring | Stephen316 | codex/catalogue-fillet-builder → main |
| [#493](https://github.com/TryUniCAD/Kit/pull/493) | feat(research): integrate checkpoint-safe catalogue recovery | Stephen316 | codex/programme-cache-delivery → codex/programme-cache-integration-base |
| [#494](https://github.com/TryUniCAD/Kit/pull/494) | feat(research): retain bounded fillet qualification composition | Stephen316 | codex/programme-fillet-qualification → codex/programme-cache-delivery (stack parent #493) |
| [#495](https://github.com/TryUniCAD/Kit/pull/495) | feat(research): add bounded angle-distance chamfer catalogue builder | Stephen316 | codex/catalogue-chamfer-builder → main |
| [#496](https://github.com/TryUniCAD/Kit/pull/496) | fix(research): retain reserved modes in final programme runtime | Stephen316 | codex/programme-final-runtime → codex/programme-fillet-qualification (stack parent #494) |
| [#497](https://github.com/TryUniCAD/Kit/pull/497) | fix(solidworks): omit fabricated chamfer termination metadata | Stephen316 | codex/catalogue-decoder-root-causes → main |
| [#498](https://github.com/TryUniCAD/Kit/pull/498) | feat(research): add bounded typed simple hole catalogue builder | Stephen316 | codex/catalogue-simple-hole-builder → main |
| [#499](https://github.com/TryUniCAD/Kit/pull/499) | feat(research): retain measured chamfer qualification composition | Stephen316 | codex/programme-chamfer-qualification → main |
| [#500](https://github.com/TryUniCAD/Kit/pull/500) | docs(research): prepare bounded chamfer semantic controls | Stephen316 | codex/chamfer-semantic-controls → main |
| [#504](https://github.com/TryUniCAD/Kit/pull/504) | docs: record matched solidworks desktop timing | Stephen316 | codex/fair-trial-comparison → main |
| [#505](https://github.com/TryUniCAD/Kit/pull/505) | research(solidworks): preserve grouped simple-hole decoder findings | Stephen316 | codex/simple-hole-decoder → main |
| [#506](https://github.com/TryUniCAD/Kit/pull/506) | Add qualification-only inward-shell catalogue builder | Stephen316 | codex/catalogue-inward-shell-builder → main |
| [#507](https://github.com/TryUniCAD/Kit/pull/507) | fix(research): retain pending work during sqlite contention | Stephen316 | codex/supervisor-native-pending-lock → main |
| [#508](https://github.com/TryUniCAD/Kit/pull/508) | Decode Fusion tracking ownership and restore native form reports | jdharcourt | feat/cad-scope-completion-20261205 → fix/reviewer-source-completeness-20261205 (stack parent #516) |
| [#509](https://github.com/TryUniCAD/Kit/pull/509) | feat(research): deliver bounded positive-x move controls | Stephen316 | codex/catalogue-move-body-delivery → main |
| [#510](https://github.com/TryUniCAD/Kit/pull/510) | Decode checked Fusion top face offset semantics | jdharcourt | feat/fusion-offset-face-strict-20261205 → feat/cad-scope-completion-20261205 (stack parent #508) |
| [#511](https://github.com/TryUniCAD/Kit/pull/511) | fix(solidworks): preserve exact metric move coordinates | Stephen316 | codex/catalogue-move-metric-delivery → main |
| [#512](https://github.com/TryUniCAD/Kit/pull/512) | feat(research): qualify uniform origin scale-body controls | Stephen316 | codex/catalogue-scale-body-delivery → main |
| [#513](https://github.com/TryUniCAD/Kit/pull/513) | Decode checked blind-hole semantics and retained sketch snapshots | jdharcourt | feat/fusion-hole-strict-20261205 → feat/fusion-offset-face-strict-20261205 (stack parent #510) |
| [#514](https://github.com/TryUniCAD/Kit/pull/514) | feat(ci): run CodeQL once on non-decoding pull requests | jdharcourt | feat/decoding-pr-codeql-20261205 → feat/decoding-research-ci-20261204 (stack parent #467) |
| [#515](https://github.com/TryUniCAD/Kit/pull/515) | Decode checked Fusion body mirror semantics | jdharcourt | feat/fusion-mirror-strict-20261205 → feat/fusion-hole-strict-20261205 (stack parent #513) |
| [#516](https://github.com/TryUniCAD/Kit/pull/516) | fix(review): require complete source assessment within existing limits | jdharcourt | fix/reviewer-source-completeness-20261205 → main |
| [#517](https://github.com/TryUniCAD/Kit/pull/517) | feat(research): add bounded inward neutral draft controls | Stephen316 | codex/catalogue-neutral-draft-delivery → main |
| [#518](https://github.com/TryUniCAD/Kit/pull/518) | fix(solidworks): read saved point-distance records and handles | Stephen316 | codex/catalogue-sketch-g2-decoder → main |
| [#520](https://github.com/TryUniCAD/Kit/pull/520) | fix(research): preserve first-phase primary failures | Stephen316 | codex/catalogue-first-primary-failure → main |
| [#521](https://github.com/TryUniCAD/Kit/pull/521) | research: add bounded unmerged mirror-body qualification | Stephen316 | codex/catalogue-mirror-body-builder → main |
| [#522](https://github.com/TryUniCAD/Kit/pull/522) | feat(research): group unresolved rules for Codex and offline replay | Stephen316 | feat/solidworks-codex-gap-replay → main |
| [#523](https://github.com/TryUniCAD/Kit/pull/523) | fix(research): prevent repeated SOLIDWORKS desktop trial failures | Stephen316 | codex/trial-pipeline-redesign → main |
| [#524](https://github.com/TryUniCAD/Kit/pull/524) | feat: run saved SOLIDWORKS repairs in the automated programme | Stephen316 | codex/solidworks-auto-repair → feat/solidworks-codex-gap-replay (stack parent #522) |
| [#525](https://github.com/TryUniCAD/Kit/pull/525) | docs: accept explicit merges from users with merge permission | Stephen316 | codex/merge-permission-guidance → main |
| [#526](https://github.com/TryUniCAD/Kit/pull/526) | feat: show expected and actual saved SOLIDWORKS failures to Codex | Stephen316 | codex/solidworks-failure-details → codex/solidworks-auto-repair (stack parent #524) |
| [#527](https://github.com/TryUniCAD/Kit/pull/527) | perf: cache and batch saved SOLIDWORKS repair checks | Stephen316 | codex/solidworks-replay-speed → codex/solidworks-failure-details (stack parent #526) |
| [#528](https://github.com/TryUniCAD/Kit/pull/528) | fix: verify PR merge parents against the live target ref | jdharcourt | fix/pr516-trusted-merge-base-20261205 → main |
| [#529](https://github.com/TryUniCAD/Kit/pull/529) | feat(research): consolidate catalogue lifecycle and recovery | Stephen316 | codex/catalogue-lifecycle-integration-20261205 → main |
| [#530](https://github.com/TryUniCAD/Kit/pull/530) | feat(research): integrate bounded catalogue builders | Stephen316 | codex/catalogue-builder-integration → main |
| [#531](https://github.com/TryUniCAD/Kit/pull/531) | docs: clarify normal pull request handoffs | Stephen316 | codex/normal-pr-handoffs → main |
| [#532](https://github.com/TryUniCAD/Kit/pull/532) | feat(research): qualify corrections after reader writer failures | Stephen316 | codex/reader-writer-correction → main |
| [#533](https://github.com/TryUniCAD/Kit/pull/533) | feat(research): retain continuous reader writer batches | Stephen316 | codex/continuous-reader-writer → main |
| [#534](https://github.com/TryUniCAD/Kit/pull/534) | fix(solidworks): preserve typed intent after independent saved edits | Stephen316 | codex/saved-edit-typed-intent → main |
| [#535](https://github.com/TryUniCAD/Kit/pull/535) | fix(research): retry confirmed owned heap exits after COM worker failure | Stephen316 | codex/native-crash-retry → main |
| [#536](https://github.com/TryUniCAD/Kit/pull/536) | feat(research): consolidate remaining SOLIDWORKS research deliveries | Stephen316 | codex/remaining-research-consolidation → main |
| [#545](https://github.com/TryUniCAD/Kit/pull/545) | feat(research): expose authenticated retained owner evidence | Stephen316 | codex/investigator-operator-boundary → codex/investigator-loader-integration (stack parent #543) |
| [#544](https://github.com/TryUniCAD/Kit/pull/544) | feat(research): trace authenticated serializer owners | Stephen316 | codex/serializer-owner-chain → main |
| [#543](https://github.com/TryUniCAD/Kit/pull/543) | feat(research): authenticate investigator loader queries | Stephen316 | codex/investigator-loader-integration → codex/research-investigator (stack parent #541) |
| [#541](https://github.com/TryUniCAD/Kit/pull/541) | feat(research): add a persistent typed tool investigator | Stephen316 | codex/research-investigator → codex/shared-repair-wait (stack parent #540) |
| [#542](https://github.com/TryUniCAD/Kit/pull/542) | feat(research): expose authenticated local loader queries | Stephen316 | codex/local-loader-evidence → main |
| [#1](https://github.com/TryUniCAD/Kit/pull/1) | chore(deps-dev): update hatchling requirement from >=1.26 to >=1.31.0 | dependabot[bot] | dependabot/uv/hatchling-gte-1.31.0 → main |
| [#2](https://github.com/TryUniCAD/Kit/pull/2) | chore(deps): bump pywin32 from 311 to 312 | dependabot[bot] | dependabot/uv/pywin32-312 → main |
| [#3](https://github.com/TryUniCAD/Kit/pull/3) | chore(license): SPDX PolyForm Strict headers, header guard workflow, gitignore cleanup | usehoplite[bot] | hoplite/karystos-e17459ab → main |
| [#4](https://github.com/TryUniCAD/Kit/pull/4) | Add GitHub community health files | usehoplite[bot] | hoplite/kroton-6b5ad311 → main |
| [#5](https://github.com/TryUniCAD/Kit/pull/5) | Pin GitHub Actions to immutable commit SHAs and pin runner versions | usehoplite[bot] | hoplite/rhegion-38cb379d → main |
| [#6](https://github.com/TryUniCAD/Kit/pull/6) | chore(deps): bump actions/checkout from 4.4.0 to 7.0.1 | dependabot[bot] | dependabot/github_actions/actions/checkout-7.0.1 → main |
| [#7](https://github.com/TryUniCAD/Kit/pull/7) | chore(deps): bump actions/setup-python from 5.6.0 to 7.0.0 | dependabot[bot] | dependabot/github_actions/actions/setup-python-7.0.0 → main |
| [#8](https://github.com/TryUniCAD/Kit/pull/8) | Pin build/dev dependency versions exactly in pyproject.toml | usehoplite[bot] | hoplite/poseidonia-85de240b → main |
| [#9](https://github.com/TryUniCAD/Kit/pull/9) | Migrate Kiro steering to portable Agent Skills | usehoplite[bot] | hoplite/korkyra-190dde3f → main |
| [#10](https://github.com/TryUniCAD/Kit/pull/10) | Odinglynn/gitignore updates | odinglyn0 | odinglynn/gitignore-updates → main |
| [#11](https://github.com/TryUniCAD/Kit/pull/11) | Add portable Agent Skills steering | usehoplite[bot] | hoplite/korkyra-190dde3f → main |
| [#12](https://github.com/TryUniCAD/Kit/pull/12) | Odinglynn/para 417 kit remove donor streams | odinglyn0 | odinglynn/para-417-kit-remove-donor-streams → main |
| [#13](https://github.com/TryUniCAD/Kit/pull/13) | Refactor SDK declarations into focused modules | usehoplite[bot] | hoplite/phleious-ad632b14 → main |
| [#14](https://github.com/TryUniCAD/Kit/pull/14) | chore(deps-dev): bump hatchling from 1.31.0 to 1.32.0 | dependabot[bot] | dependabot/uv/hatchling-1.32.0 → main |
| [#15](https://github.com/TryUniCAD/Kit/pull/15) | chore(deps-dev): bump black from 25.12.0 to 26.3.1 in the uv group across 1 directory | dependabot[bot] | dependabot/uv/uv-b7f5c28099 → main |
| [#16](https://github.com/TryUniCAD/Kit/pull/16) | Automate remediation of missing SPDX headers in PRs | usehoplite[bot] | hoplite/plataia-a866c3a0 → main |
| [#17](https://github.com/TryUniCAD/Kit/pull/17) | Codex/repository structure hardening | odinglyn0 | codex/repository-structure-hardening → main |
| [#18](https://github.com/TryUniCAD/Kit/pull/18) | Add blocking CI: security scanners, strict quality gates, and full test suites | odinglyn0 | codex/create-github-workflows-for-security-and-testing → main |
| [#19](https://github.com/TryUniCAD/Kit/pull/19) | Bump black from 26.3.1 to 26.5.1 | dependabot[bot] | dependabot/uv/black-26.5.1 → main |
| [#20](https://github.com/TryUniCAD/Kit/pull/20) | Bump github/codeql-action/analyze from faaa5d804fc648d0fdb28822a8e36cf7d0a6132c to ff2f1c621b7f889edc0d3c761ac2e6a3f8cdb0dd | dependabot[bot] | dependabot/github_actions/github/codeql-action/analyze-ff2f1c621b7f889edc0d3c761ac2e6a3f8cdb0dd → main |
| [#21](https://github.com/TryUniCAD/Kit/pull/21) | Bump actions/cache/restore from 4.2.3 to 6.1.0 | dependabot[bot] | dependabot/github_actions/actions/cache/restore-6.1.0 → main |
| [#22](https://github.com/TryUniCAD/Kit/pull/22) | Bump actions/cache/save from 4.2.3 to 6.1.0 | dependabot[bot] | dependabot/github_actions/actions/cache/save-6.1.0 → main |
| [#23](https://github.com/TryUniCAD/Kit/pull/23) | Bump github/codeql-action/init from faaa5d804fc648d0fdb28822a8e36cf7d0a6132c to ff2f1c621b7f889edc0d3c761ac2e6a3f8cdb0dd | dependabot[bot] | dependabot/github_actions/github/codeql-action/init-ff2f1c621b7f889edc0d3c761ac2e6a3f8cdb0dd → main |
| [#24](https://github.com/TryUniCAD/Kit/pull/24) | Bump astral-sh/setup-uv from 9.0.0 to 10.0.1 | dependabot[bot] | dependabot/github_actions/astral-sh/setup-uv-10.0.1 → main |
| [#25](https://github.com/TryUniCAD/Kit/pull/25) | Bump hatchling from 1.32.0 to 1.32.3 | dependabot[bot] | dependabot/uv/hatchling-1.32.3 → main |
| [#26](https://github.com/TryUniCAD/Kit/pull/26) | Bump hatchling from 1.32.0 to 1.32.4 | dependabot[bot] | dependabot/uv/hatchling-1.32.4 → main |
| [#27](https://github.com/TryUniCAD/Kit/pull/27) | Bump black from 26.3.1 to 26.10.0 | dependabot[bot] | dependabot/uv/black-26.10.0 → main |
| [#28](https://github.com/TryUniCAD/Kit/pull/28) | Bump black from 26.3.1 to 26.10.1 | dependabot[bot] | dependabot/uv/black-26.10.1 → main |
| [#29](https://github.com/TryUniCAD/Kit/pull/29) | Bump astral-sh/setup-uv from 9.0.0 to 10.3.0 | dependabot[bot] | dependabot/github_actions/astral-sh/setup-uv-10.3.0 → main |
| [#30](https://github.com/TryUniCAD/Kit/pull/30) | chore: set codeowner and fix python formatting | odinglyn0 | codex/odinglyn0-codeowner → main |
| [#31](https://github.com/TryUniCAD/Kit/pull/31) | chore: adopt mit license and credit project authors | odinglyn0 | codex/mit-license-credits → main |
| [#32](https://github.com/TryUniCAD/Kit/pull/32) | Bump setuptools from 80.9.0 to 84.0.0 | dependabot[bot] | dependabot/uv/setuptools-84.0.0 → main |
| [#33](https://github.com/TryUniCAD/Kit/pull/33) | Bump zizmor from 1.29.0 to 1.30.1 | dependabot[bot] | dependabot/uv/zizmor-1.30.1 → main |
| [#34](https://github.com/TryUniCAD/Kit/pull/34) | Bump mypy from 2.3.1 to 2.4.0 | dependabot[bot] | dependabot/uv/mypy-2.4.0 → main |
| [#35](https://github.com/TryUniCAD/Kit/pull/35) | Bump types-pywin32 from 312.0.0.20260817 to 312.0.0.20261006 | dependabot[bot] | dependabot/uv/types-pywin32-312.0.0.20261006 → main |
| [#36](https://github.com/TryUniCAD/Kit/pull/36) | Bump checkov from 3.3.11 to 3.3.29 | dependabot[bot] | dependabot/uv/checkov-3.3.29 → main |
| [#37](https://github.com/TryUniCAD/Kit/pull/37) | Bump ossf/scorecard-action from 55891bbd73f2425e97637d96e306fc9d491d0b21 to 2d1146689b8cda280b9bc96326124645441f03bc | dependabot[bot] | dependabot/github_actions/ossf/scorecard-action-2d1146689b8cda280b9bc96326124645441f03bc → main |
| [#38](https://github.com/TryUniCAD/Kit/pull/38) | Bump actions/github-script from 8.0.0 to 9.0.0 | dependabot[bot] | dependabot/github_actions/actions/github-script-9.0.0 → main |
| [#39](https://github.com/TryUniCAD/Kit/pull/39) | chore: adopt mit license and credit project authors | odinglyn0 | codex/mit-license-replacement → main |
| [#40](https://github.com/TryUniCAD/Kit/pull/40) | test: remove unit tests and preserve integration and quality coverage | odinglyn0 | codex/remove-unit-tests → main |
| [#41](https://github.com/TryUniCAD/Kit/pull/41) | test: remove remaining unit tests and ban them in agent guidance | odinglyn0 | codex/ban-unit-tests → main |
| [#42](https://github.com/TryUniCAD/Kit/pull/42) | Add Fusion research corpus, explicit reader, and editable FreeCAD projections | Stephen316 | unicad-local → main |
| [#43](https://github.com/TryUniCAD/Kit/pull/43) | Bump astral-sh/setup-uv from 9.0.0 to 10.3.1 | dependabot[bot] | dependabot/github_actions/astral-sh/setup-uv-10.3.1 → main |
| [#44](https://github.com/TryUniCAD/Kit/pull/44) | Bump dlint from 0.16.0 to 0.17.0 | dependabot[bot] | dependabot/uv/dlint-0.17.0 → main |
| [#45](https://github.com/TryUniCAD/Kit/pull/45) | Bump astral-sh/setup-uv from 9.0.0 to 10.3.2 | dependabot[bot] | dependabot/github_actions/astral-sh/setup-uv-10.3.2 → main |
| [#46](https://github.com/TryUniCAD/Kit/pull/46) | Bump astral-sh/setup-uv from 9.0.0 to 10.3.3 | dependabot[bot] | dependabot/github_actions/astral-sh/setup-uv-10.3.3 → main |
| [#47](https://github.com/TryUniCAD/Kit/pull/47) | Bump joserfc from 1.7.4 to 1.7.6 in the uv group across 1 directory | dependabot[bot] | dependabot/uv/uv-a49304fd11 → main |
| [#48](https://github.com/TryUniCAD/Kit/pull/48) | chore: exempt re workspace from code standards | odinglyn0 | codex/exempt-re-standards → main |
| [#49](https://github.com/TryUniCAD/Kit/pull/49) | ci: add merge queue and standard pr practice | odinglyn0 | codex/merge-queue-standard-pr-practice → main |
| [#50](https://github.com/TryUniCAD/Kit/pull/50) | docs: curate wiki and require documentation for additions | cubic-dev-ai[bot] | cubic/wiki-sync → main |
| [#51](https://github.com/TryUniCAD/Kit/pull/51) | fix(solidworks): repair native geometry and versioned file roundtrips | odinglyn0 | codex/solidworks-native-io → main |
| [#52](https://github.com/TryUniCAD/Kit/pull/52) | Bump actions/upload-artifact from 4.6.2 to 7.0.2 | dependabot[bot] | dependabot/github_actions/actions/upload-artifact-7.0.2 → main |
| [#53](https://github.com/TryUniCAD/Kit/pull/53) | Bump ossf/scorecard-action from 2.4.4 to 2.5.0 | dependabot[bot] | dependabot/github_actions/ossf/scorecard-action-2.5.0 → main |
| [#54](https://github.com/TryUniCAD/Kit/pull/54) | Bump zizmor from 1.30.1 to 1.31.1 | dependabot[bot] | dependabot/uv/zizmor-1.31.1 → main |
| [#55](https://github.com/TryUniCAD/Kit/pull/55) | Bump setuptools from 84.1.0 to 84.2.1 | dependabot[bot] | dependabot/uv/setuptools-84.2.1 → main |
| [#56](https://github.com/TryUniCAD/Kit/pull/56) | Bump pip-audit from 2.9.0 to 2.10.1 | dependabot[bot] | dependabot/uv/pip-audit-2.10.1 → main |
| [#57](https://github.com/TryUniCAD/Kit/pull/57) | Bump ruff from 0.16.3 to 0.17.3 | dependabot[bot] | dependabot/uv/ruff-0.17.3 → main |
| [#58](https://github.com/TryUniCAD/Kit/pull/58) | Bump checkov from 3.3.30 to 3.4.0 | dependabot[bot] | dependabot/uv/checkov-3.4.0 → main |
| [#59](https://github.com/TryUniCAD/Kit/pull/59) | docs: centralize review bot requests and require skill activation | odinglyn0 | codex/review-bot-source → main |
| [#60](https://github.com/TryUniCAD/Kit/pull/60) | docs: record transient ci artifact publication errors | odinglyn0 | codex/merge-dependabot-20261109 → main |
| [#61](https://github.com/TryUniCAD/Kit/pull/61) | Bump pyright from 1.1.411 to 1.1.414 | dependabot[bot] | dependabot/uv/pyright-1.1.414 → main |
| [#62](https://github.com/TryUniCAD/Kit/pull/62) | Bump hatchling from 1.32.0 to 1.33.0 | dependabot[bot] | dependabot/uv/hatchling-1.33.0 → main |
| [#63](https://github.com/TryUniCAD/Kit/pull/63) | Bump types-pywin32 from 312.0.0.20261006 to 312.0.0.20261031 | dependabot[bot] | dependabot/uv/types-pywin32-312.0.0.20261031 → main |
| [#64](https://github.com/TryUniCAD/Kit/pull/64) | Bump checkov from 3.4.0 to 3.4.3 | dependabot[bot] | dependabot/uv/checkov-3.4.3 → main |
| [#65](https://github.com/TryUniCAD/Kit/pull/65) | Bump semgrep from 1.181.0 to 1.183.0 | dependabot[bot] | dependabot/uv/semgrep-1.183.0 → main |
| [#66](https://github.com/TryUniCAD/Kit/pull/66) | fix(ci): exclude automated review providers from aggregation | odinglyn0 | codex/review-bot-ci-exclusions → main |
| [#67](https://github.com/TryUniCAD/Kit/pull/67) | fix(ci): enforce pr reviews and complete queue acceptance | odinglyn0 | codex/merge-queue-scorecard-20261110 → main |
| [#68](https://github.com/TryUniCAD/Kit/pull/68) | Bump types-pywin32 from 312.0.0.20261031 to 312.0.0.20261104 | dependabot[bot] | dependabot/uv/types-pywin32-312.0.0.20261104 → main |
| [#69](https://github.com/TryUniCAD/Kit/pull/69) | Bump zizmor from 1.31.1 to 1.32.0 | dependabot[bot] | dependabot/uv/zizmor-1.32.0 → main |
| [#70](https://github.com/TryUniCAD/Kit/pull/70) | Bump mypy from 2.4.0 to 2.4.1 | dependabot[bot] | dependabot/uv/mypy-2.4.1 → main |
| [#71](https://github.com/TryUniCAD/Kit/pull/71) | docs(readme): refresh links, badges and star history | odinglyn0 | codex/readme-star-history → main |
| [#72](https://github.com/TryUniCAD/Kit/pull/72) | fix(ci): repair merge queue validation and configure reviewers | odinglyn0 | codex/restore-greptile-reviewer → main |
| [#73](https://github.com/TryUniCAD/Kit/pull/73) | docs: expand user documentation and standards evidence | odinglyn0 | codex/documentation-standards → main |
| [#74](https://github.com/TryUniCAD/Kit/pull/74) | feat(review): centralize reviewers and require every approval | odinglyn0 | codex/configurable-reviewers → main |
| [#75](https://github.com/TryUniCAD/Kit/pull/75) | feat(release): publish commit archives and unicad-kit | odinglyn0 | codex/commit-releases → main |
| [#76](https://github.com/TryUniCAD/Kit/pull/76) | fix(ci): allowlist all PR and merge queue checks | odinglyn0 | codex/exclude-review-bots-from-ci → main |
| [#77](https://github.com/TryUniCAD/Kit/pull/77) | feat(release): publish on pushes to main | odinglyn0 | codex/publish-on-push → main |
| [#78](https://github.com/TryUniCAD/Kit/pull/78) | chore: remove retired review providers from config | odinglyn0 | codex/remove-retired-review-providers → main |
| [#79](https://github.com/TryUniCAD/Kit/pull/79) | test(ci): rehearse queue jobs on current main | odinglyn0 | codex/queue-rehearsal-0ac42013 → main |
| [#80](https://github.com/TryUniCAD/Kit/pull/80) | docs: make change records and gotchas independent | odinglyn0 | codex/reduce-documentation-conflicts → main |
| [#81](https://github.com/TryUniCAD/Kit/pull/81) | feat(release): version pypi builds by commit count | odinglyn0 | codex/pypi-commit-versions → main |
| [#82](https://github.com/TryUniCAD/Kit/pull/82) | fix(ci): prevent breaking change label run cancellations | odinglyn0 | codex/prevent-breaking-label-cancellations → main |
| [#83](https://github.com/TryUniCAD/Kit/pull/83) | fix(ci): check readme contracts before queue acceptance | odinglyn0 | codex/repair-readme-ci-20261111 → main |
| [#84](https://github.com/TryUniCAD/Kit/pull/84) | docs: use pip in the conversion quickstart | odinglyn0 | codex/pypi-convert-readme → main |
| [#85](https://github.com/TryUniCAD/Kit/pull/85) | fix: update copyright information and remove references to Parashell in pyproject.toml | odinglyn0 | odinglynn/update-pyproject → main |
| [#86](https://github.com/TryUniCAD/Kit/pull/86) | fix(ci): restore required pyproject spdx notice | odinglyn0 | codex/repair-pyproject-spdx-20261111 → main |
| [#87](https://github.com/TryUniCAD/Kit/pull/87) | fix(ci): allow verified retirement of the header workflow | odinglyn0 | codex/retire-spdx-ci-bootstrap-20261111 → main |
| [#88](https://github.com/TryUniCAD/Kit/pull/88) | chore(repo): remove spdx notices and enforcement | odinglyn0 | codex/remove-spdx-headers-20261111 → main |
| [#89](https://github.com/TryUniCAD/Kit/pull/89) | Remove greptile review from ReviewBot configuration | odinglyn0 | odinglyn0-patch-1 → main |
| [#90](https://github.com/TryUniCAD/Kit/pull/90) | Delete files directory | odinglyn0 | odinglyn0-patch-1 → main |
| [#91](https://github.com/TryUniCAD/Kit/pull/91) | Swap author and maintainer names in pyproject.toml | odinglyn0 | odinglyn0-patch-2 → main |
| [#92](https://github.com/TryUniCAD/Kit/pull/92) | feat(fusion): implement native document reader and independent writer | odinglyn0 | codex/fusion-native-io → main |
| [#93](https://github.com/TryUniCAD/Kit/pull/93) | chore(review): exclude documentation and research paths from automated review | odinglyn0 | codex/review-path-exclusions → main |
| [#95](https://github.com/TryUniCAD/Kit/pull/95) | chore(re): move examples into vendor research directories | odinglyn0 | codex/move-examples-into-re → main |
| [#96](https://github.com/TryUniCAD/Kit/pull/96) | fix(ci): reuse pr ci for squash merge queue candidates | odinglyn0 | codex/squash-queue-ci-reuse → main |
| [#97](https://github.com/TryUniCAD/Kit/pull/97) | feat(ci): publish pr diff breakdown reports | odinglyn0 | codex/diff-breakdown → main |
| [#98](https://github.com/TryUniCAD/Kit/pull/98) | fix(re): refresh program facade hashes after notice removal | odinglyn0 | codex/fix-program-facade-hash → main |
| [#99](https://github.com/TryUniCAD/Kit/pull/99) | feat(ci): shard the merge queue test suite at runtime | odinglyn0 | codex/shard-test-suite → main |
| [#100](https://github.com/TryUniCAD/Kit/pull/100) | test(ci): cover the diff breakdown repository identity guard | odinglyn0 | codex/fix-diff-breakdown-codeql → main |
| [#101](https://github.com/TryUniCAD/Kit/pull/101) | fix(ci): grant CodeQL security-events read permission | odinglyn0 | fix/codeql-security-events-permission → main |
| [#102](https://github.com/TryUniCAD/Kit/pull/102) | perf(ci): run merge queue test shards on every runner cpu | odinglyn0 | codex/beefy-test-shards → main |
| [#103](https://github.com/TryUniCAD/Kit/pull/103) | fix(ci): require code quality only when github runs it | odinglyn0 | codex/code-quality-applicability → main |
| [#104](https://github.com/TryUniCAD/Kit/pull/104) | perf(ci): reuse unchanged test results and cache queue build state | odinglyn0 | codex/queue-test-reuse → main |
| [#105](https://github.com/TryUniCAD/Kit/pull/105) | fix(release): tag releases by package version | odinglyn0 | codex/release-version-tags → main |
| [#106](https://github.com/TryUniCAD/Kit/pull/106) | chore(deps-dev): bump semgrep from 1.183.0 to 1.184.0 | dependabot[bot] | dependabot/uv/semgrep-1.184.0 → main |
| [#107](https://github.com/TryUniCAD/Kit/pull/107) | chore(deps-dev): bump ruff from 0.17.3 to 0.17.4 | dependabot[bot] | dependabot/uv/ruff-0.17.4 → main |
| [#108](https://github.com/TryUniCAD/Kit/pull/108) | feat: write native five-line blind pads | odinglyn0 | codex/solidworks-native-polyline-20261112 → main |
| [#109](https://github.com/TryUniCAD/Kit/pull/109) | feat(re): start a02 pinned corpus and paired authoring specs | jdharcourt | feat/a02-pinned-research-corpus-20261113 → main |
| [#110](https://github.com/TryUniCAD/Kit/pull/110) | feat: support native triangular blind pads | odinglyn0 | codex/solidworks-native-threepoint-20261113 → codex/solidworks-native-polyline-20261112 (stack parent #108) |
| [#111](https://github.com/TryUniCAD/Kit/pull/111) | fix(deps): pin opentelemetry 1.45.2 for GHSA-mf5v-w3w3-f6cg | odinglyn0 | codex/bump-opentelemetry → main |
| [#112](https://github.com/TryUniCAD/Kit/pull/112) | docs(re): add reverse-engineering instruction book and mandatory cad success criteria | odinglyn0 | codex/re-playbook → main |
| [#113](https://github.com/TryUniCAD/Kit/pull/113) | fix(solidworks)!: remove recorded payload writer | odinglyn0 | codex/recorded-payload-ratchet → main |
| [#114](https://github.com/TryUniCAD/Kit/pull/114) | feat(fusion): accept native cap declaration profiles | odinglyn0 | codex/fusion-cap-declarations → main |
| [#115](https://github.com/TryUniCAD/Kit/pull/115) | feat(nx): read and rewrite native nx parts | odinglyn0 | codex/nx-native-container → main |
| [#116](https://github.com/TryUniCAD/Kit/pull/116) | feat(catia): decode and write native brep | odinglyn0 | codex/catia-native → main |
| [#117](https://github.com/TryUniCAD/Kit/pull/117) | add creo psb container reader and source replay | odinglyn0 | codex/creo-psb-codec-20261114 → main |
| [#118](https://github.com/TryUniCAD/Kit/pull/118) | chore(fusion): route drawing harness rounds through KIT_DRAWING_OUT | odinglyn0 | codex/fusion-drawing-harness-output-root → main |
| [#119](https://github.com/TryUniCAD/Kit/pull/119) | feat(cli): add conversion, inspection, and deterministic research commands | jdharcourt | feat/conversion-decoding-cli → main |
| [#122](https://github.com/TryUniCAD/Kit/pull/122) | docs(fusion): record the dwg header tail as a prohibited integrity check | odinglyn0 | codex/fusion-dwg-computed-tail → main |
| [#123](https://github.com/TryUniCAD/Kit/pull/123) | docs(re): derive native sketch status and stamp boundaries | odinglyn0 | codex/solidworks-2026-profile-builders → codex/solidworks-2026-native (stack parent #121) |
| [#124](https://github.com/TryUniCAD/Kit/pull/124) | construct authored solidworks 2026 metadata records | odinglyn0 | codex/solidworks-2026-metadata-builders → codex/solidworks-2026-native (stack parent #121) |
| [#125](https://github.com/TryUniCAD/Kit/pull/125) | fix(solidworks): preserve reference ownership and shared configuration state | odinglyn0 | codex/solidworks-2026-model-builders → codex/solidworks-2026-native (stack parent #121) |
| [#126](https://github.com/TryUniCAD/Kit/pull/126) | Construct fresh SOLIDWORKS 2026 style and unit graphs | odinglyn0 | codex/solidworks-2026-style-builders → codex/solidworks-2026-native (stack parent #121) |
| [#127](https://github.com/TryUniCAD/Kit/pull/127) | fix(policy): restore rationale comment enforcement across owned sources | odinglyn0 | codex/restore-rationale-comments → main |
| [#128](https://github.com/TryUniCAD/Kit/pull/128) | test(fusion): accept authored designs in local fusion | odinglyn0 | codex/fusion-authored-design-acceptance → main |
| [#129](https://github.com/TryUniCAD/Kit/pull/129) | feat(solidworks): compute assembly bounds and audit metadata stages | odinglyn0 | codex/solidworks-2026-assembly-archives → codex/solidworks-2026-native (stack parent #121) |
| [#130](https://github.com/TryUniCAD/Kit/pull/130) | reconcile | odinglyn0 | codex/reconcile → main |
| [#131](https://github.com/TryUniCAD/Kit/pull/131) | fix(ci): validate and repair deferred queue gates | odinglyn0 | codex/rationale-merged-audit → main |
| [#132](https://github.com/TryUniCAD/Kit/pull/132) | docs(fusion): record that the drawing sheet extent comes from the dwg layout | odinglyn0 | codex/fusion-drawing-sheet-extent → main |
| [#133](https://github.com/TryUniCAD/Kit/pull/133) | docs(fusion): record that fusion applies a view scale written into the dwg | odinglyn0 | codex/fusion-drawing-view-scale → main |
| [#134](https://github.com/TryUniCAD/Kit/pull/134) | fix(policy): reject dll and dmg artifacts across git history | jdharcourt | fix/vendor-binary-guard-20261115 → main |
| [#135](https://github.com/TryUniCAD/Kit/pull/135) | docs(fusion): record that fusion places a view where the dwg viewport says | odinglyn0 | codex/fusion-drawing-view-position → main |
| [#136](https://github.com/TryUniCAD/Kit/pull/136) | fix(re): preserve native origin point identity | odinglyn0 | codex/solidworks-2026-sketch-lifecycle → codex/solidworks-2026-native (stack parent #121) |
| [#137](https://github.com/TryUniCAD/Kit/pull/137) | fix(license): update copyright to include James Harcourt | odinglyn0 | chore/contributors → main |
| [#138](https://github.com/TryUniCAD/Kit/pull/138) | docs(fusion): record the drawing acceptance verdict per criterion | odinglyn0 | codex/fusion-drawing-acceptance-record → main |
| [#139](https://github.com/TryUniCAD/Kit/pull/139) | fix: bind drawing writer records by creation index | odinglyn0 | codex/solidworks-drawing-writer-20261115 → codex/solidworks-native-polyline-20261112 (stack parent #108) |
| [#140](https://github.com/TryUniCAD/Kit/pull/140) | fix(re): preserve fresh profile ownership and update state | odinglyn0 | codex/solidworks-2026-profile-ownership → codex/solidworks-2026-native (stack parent #121) |
| [#141](https://github.com/TryUniCAD/Kit/pull/141) | feat(solidworks): construct initial assembly configuration graphs | odinglyn0 | codex/solidworks-2026-assembly-builders → codex/solidworks-2026-native (stack parent #121) |
| [#142](https://github.com/TryUniCAD/Kit/pull/142) | fix(solidworks): preserve initial configuration update state | odinglyn0 | codex/solidworks-2026-configuration-initial-state → codex/solidworks-2026-native (stack parent #121) |
| [#143](https://github.com/TryUniCAD/Kit/pull/143) | test(fusion): accept a parameter edit in a fusion-saved design | odinglyn0 | codex/fusion-param-edit-acceptance → main |
| [#144](https://github.com/TryUniCAD/Kit/pull/144) | fix(deps): patch lxml external entity vulnerability (alert 3) | jdharcourt | fix/dependabot-3-lxml-20261115 → main |
| [#145](https://github.com/TryUniCAD/Kit/pull/145) | fix(deps): patch asteval native memory escape (alert 4) | jdharcourt | fix/dependabot-4-asteval-memory-20261115b → main |
| [#146](https://github.com/TryUniCAD/Kit/pull/146) | fix(deps): patch asteval BaseException escape (alert 5) | jdharcourt | fix/dependabot-5-asteval-exceptions-20261115 → main |
| [#147](https://github.com/TryUniCAD/Kit/pull/147) | docs(security): record unpatched ecdsa blocker (alert 2) | jdharcourt | fix/dependabot-2-ecdsa-20261115 → main |
| [#148](https://github.com/TryUniCAD/Kit/pull/148) | feat(fusion): resolve the live brep topology through the journal boards | odinglyn0 | codex/fusion-brep-live-topology → main |
| [#149](https://github.com/TryUniCAD/Kit/pull/149) | feat: decode drawing dimension parameter records | odinglyn0 | codex/solidworks-drawing-followup-20261115 → codex/solidworks-native-polyline-20261112 (stack parent #108) |
| [#150](https://github.com/TryUniCAD/Kit/pull/150) | test(ci): remove historically flaky pending-gate tests | odinglyn0 | codex/remove-flaky-tests → main |
| [#151](https://github.com/TryUniCAD/Kit/pull/151) | test(fusion): prove a kit-authored design survives a fusion export | odinglyn0 | codex/fusion-export-round-trip → main |
| [#152](https://github.com/TryUniCAD/Kit/pull/152) | docs: define the conversion completion roadmap and owned backlog | jdharcourt | feat/sdk-completion-roadmap-20261115 → main |
| [#153](https://github.com/TryUniCAD/Kit/pull/153) | fix(policy): enforce directory casing across code trees | odinglyn0 | codex/whole-codebase-path-policies → main |
| [#154](https://github.com/TryUniCAD/Kit/pull/154) | docs: authorize local checks and parallel work on large PRs | odinglyn0 | codex/large-pr-workflow → main |
| [#155](https://github.com/TryUniCAD/Kit/pull/155) | fix(ci): prepare duplicate compatibility reports for retirement | odinglyn0 | codex/queue-specialised-e2e → main |
| [#156](https://github.com/TryUniCAD/Kit/pull/156) | fix(ci): run specialised compatibility in the full queue suite | odinglyn0 | codex/queue-compatibility-suite → main |
| [#157](https://github.com/TryUniCAD/Kit/pull/157) | ci: run duplicate checks in a single phase | odinglyn0 | codex/ci-phase-routing → main |
| [#159](https://github.com/TryUniCAD/Kit/pull/159) | docs: point conversion roadmap to active research pr | jdharcourt | feat/backlog-triage-20261117-5299 → main |
| [#160](https://github.com/TryUniCAD/Kit/pull/160) | chore(deps-dev): bump semgrep from 1.184.0 to 1.185.0 | dependabot[bot] | dependabot/uv/semgrep-1.185.0 → main |
| [#161](https://github.com/TryUniCAD/Kit/pull/161) | docs(research): plan Cloudflare coordination and automatic cleanup | Stephen316 | codex/plan-cloudflare-coordinator → main |
| [#162](https://github.com/TryUniCAD/Kit/pull/162) | Docs - Plan the complete hybrid experiment planner | Stephen316 | codex/hybrid-planner-main → main |
| [#163](https://github.com/TryUniCAD/Kit/pull/163) | Feat - Collect Fusion planner capability metadata | Stephen316 | codex/fusion-planner-catalog → main |
| [#164](https://github.com/TryUniCAD/Kit/pull/164) | Feat - Collect SOLIDWORKS planner capability metadata | Stephen316 | codex/solidworks-planner-catalog → main |
| [#165](https://github.com/TryUniCAD/Kit/pull/165) | chore(deps-dev): bump checkov from 3.4.3 to 3.4.4 | dependabot[bot] | dependabot/uv/checkov-3.4.4 → main |
| [#166](https://github.com/TryUniCAD/Kit/pull/166) | fix(freecad): preserve hidden sketch drivers | odinglyn0 | codex/freecad-hidden-sketches → main |
| [#167](https://github.com/TryUniCAD/Kit/pull/167) | docs(solidworks): record 2026 archive compatibility | odinglyn0 | codex/solidworks-2026-archive-evidence → main |
| [#168](https://github.com/TryUniCAD/Kit/pull/168) | WIP - Run the SOLIDWORKS and Fusion feature catalogues in one batch | Stephen316 | wip/pr158-cad-catalogue-runner → main |
| [#170](https://github.com/TryUniCAD/Kit/pull/170) | fix(convert): preserve staged companion files | odinglyn0 | codex/staged-companion-publication → main |
| [#171](https://github.com/TryUniCAD/Kit/pull/171) | fix(solidworks): preserve current parasolid fin orientation | odinglyn0 | codex/solidworks-terminal-fin → main |
| [#172](https://github.com/TryUniCAD/Kit/pull/172) | fix(solidworks): read planar imported local bodies | odinglyn0 | codex/solidworks-local-import-readback → main |
| [#173](https://github.com/TryUniCAD/Kit/pull/173) | feat(solidworks): extract typed archive wire primitives | odinglyn0 | codex/solidworks-archive-core → main |
| [#174](https://github.com/TryUniCAD/Kit/pull/174) | feat(solidworks): extract typed archive objects and maps | odinglyn0 | codex/solidworks-archive-objects → main |
| [#175](https://github.com/TryUniCAD/Kit/pull/175) | feat(solidworks): extract standalone archive headers | odinglyn0 | codex/solidworks-archive-headers → main |
| [#176](https://github.com/TryUniCAD/Kit/pull/176) | feat(solidworks): extract counted archive body rows | odinglyn0 | codex/solidworks-counted-body-rows → main |
| [#177](https://github.com/TryUniCAD/Kit/pull/177) | feat(solidworks): extract archive body value fields | odinglyn0 | codex/solidworks-archive-body-values → main |
| [#178](https://github.com/TryUniCAD/Kit/pull/178) | Serialize typed SOLIDWORKS configuration directories | odinglyn0 | codex/solidworks-configuration-directory → main |
| [#179](https://github.com/TryUniCAD/Kit/pull/179) | chore(deps-dev): bump checkov from 3.4.4 to 3.4.5 | dependabot[bot] | dependabot/uv/checkov-3.4.5 → main |
| [#180](https://github.com/TryUniCAD/Kit/pull/180) | chore(deps-dev): bump ruff from 0.17.4 to 0.17.5 | dependabot[bot] | dependabot/uv/ruff-0.17.5 → main |
| [#181](https://github.com/TryUniCAD/Kit/pull/181) | Frame typed SOLIDWORKS KeyWords XML | odinglyn0 | codex/solidworks-keyword-framing → main |
| [#182](https://github.com/TryUniCAD/Kit/pull/182) | feat(research): request codex advice when deterministic inference stalls | jdharcourt | feat/pr158-review-20261120 → feat/pr94-automation-only-20261117 (stack parent #158) |
| [#183](https://github.com/TryUniCAD/Kit/pull/183) | Read compatible SOLIDWORKS part text with its saved owner | odinglyn0 | codex/solidworks-literal-part-properties → main |
| [#184](https://github.com/TryUniCAD/Kit/pull/184) | Model SOLIDWORKS KeyWords indexes as typed rows | odinglyn0 | codex/solidworks-keyword-typed → main |
| [#185](https://github.com/TryUniCAD/Kit/pull/185) | Read SOLIDWORKS configuration unit tables | odinglyn0 | codex/solidworks-config-unit-tables → main |
| [#186](https://github.com/TryUniCAD/Kit/pull/186) | Read SOLIDWORKS configuration relation and color fields | odinglyn0 | codex/solidworks-config-member-fields → main |
| [#187](https://github.com/TryUniCAD/Kit/pull/187) | Read bounded SOLIDWORKS configuration feature owners | odinglyn0 | codex/solidworks-config-field-actions → main |
| [#188](https://github.com/TryUniCAD/Kit/pull/188) | Link SOLIDWORKS part configuration starts to their ModelHeader | odinglyn0 | codex/solidworks-config-model-header-link → main |
| [#189](https://github.com/TryUniCAD/Kit/pull/189) | Read SOLIDWORKS configuration thread and partition mark owners | odinglyn0 | codex/solidworks-config-thread-action → main |
| [#190](https://github.com/TryUniCAD/Kit/pull/190) | Read bounded SOLIDWORKS configuration mass and bounds caches | odinglyn0 | codex/solidworks-config-caches → main |
| [#191](https://github.com/TryUniCAD/Kit/pull/191) | Read bounded SOLIDWORKS configuration scene owners | odinglyn0 | codex/solidworks-config-light-actions → main |
| [#192](https://github.com/TryUniCAD/Kit/pull/192) | Read bounded SOLIDWORKS configuration views and context | odinglyn0 | codex/solidworks-config-view-context → main |
| [#193](https://github.com/TryUniCAD/Kit/pull/193) | Bound SOLIDWORKS configuration section and ghost reads | odinglyn0 | codex/solidworks-config-section-framing → main |
| [#194](https://github.com/TryUniCAD/Kit/pull/194) | Read bounded SOLIDWORKS configuration atom managers | odinglyn0 | codex/solidworks-config-atom-manager → main |
| [#195](https://github.com/TryUniCAD/Kit/pull/195) | Read bounded lightweight SOLIDWORKS material owners | odinglyn0 | codex/solidworks-config-material-owners → main |
| [#196](https://github.com/TryUniCAD/Kit/pull/196) | Pause, resume, and group CAD catalogue runs | Stephen316 | codex/catalogue-device-workflow → main |
| [#197](https://github.com/TryUniCAD/Kit/pull/197) | Read bounded SOLIDWORKS configuration field modes | odinglyn0 | codex/solidworks-config-field-modes → main |
| [#198](https://github.com/TryUniCAD/Kit/pull/198) | Read bounded SOLIDWORKS configuration font fields | odinglyn0 | codex/solidworks-config-annotation-font → main |
| [#199](https://github.com/TryUniCAD/Kit/pull/199) | Emit bounded SOLIDWORKS configuration atom managers | odinglyn0 | codex/solidworks-config-atom-codec → main |
| [#201](https://github.com/TryUniCAD/Kit/pull/201) | Stabilize the calibration sweep fixture in the merge queue | odinglyn0 | codex/research-calibration-queue → main |
| [#202](https://github.com/TryUniCAD/Kit/pull/202) | Construct fresh SOLIDWORKS part headers | odinglyn0 | codex/solidworks-fresh-part-headers → main |
| [#203](https://github.com/TryUniCAD/Kit/pull/203) | Export qualified reader and writer patches from decoding runs | jdharcourt | feat/verified-codec-promotion → main |
| [#204](https://github.com/TryUniCAD/Kit/pull/204) | Start research runs from a CAD file and retain unresolved ranges | jdharcourt | feat/file-driven-decoder → main |
| [#205](https://github.com/TryUniCAD/Kit/pull/205) | Model ordinary SOLIDWORKS part Definition streams | odinglyn0 | codex/solidworks-ordinary-part-definition → main |
| [#206](https://github.com/TryUniCAD/Kit/pull/206) | Model SOLIDWORKS History and Biography streams | odinglyn0 | codex/solidworks-stream-history → main |
| [#207](https://github.com/TryUniCAD/Kit/pull/207) | feat(research): author parameterized catalogue samples before decoding | Stephen316 | codex/catalogue-native-authoring → main |
| [#208](https://github.com/TryUniCAD/Kit/pull/208) | Publish research signal readiness atomically | odinglyn0 | codex/research-signal-readiness → main |
| [#209](https://github.com/TryUniCAD/Kit/pull/209) | Add ordered research scopes and automatic native API verification | jdharcourt | feat/research-decoding-verification-audit-20261120 → main |
| [#210](https://github.com/TryUniCAD/Kit/pull/210) | fix(research): preserve calibration failure stages | odinglyn0 | codex/research-calibration-errors → main |
| [#211](https://github.com/TryUniCAD/Kit/pull/211) | Patch the wcmatch development dependency | odinglyn0 | codex/kit-wcmatch-security → main |
| [#212](https://github.com/TryUniCAD/Kit/pull/212) | Synchronize catalogue pause at first settlement | odinglyn0 | codex/catalogue-pause-fixture → main |
| [#213](https://github.com/TryUniCAD/Kit/pull/213) | Preserve a single total angle for symmetric revolves | odinglyn0 | codex/portable-revolve-total-angle → main |
| [#214](https://github.com/TryUniCAD/Kit/pull/214) | Bind FreeCAD Pad expressions to their sketch constraints | odinglyn0 | codex/freecad-local-sketch-expression → main |
| [#215](https://github.com/TryUniCAD/Kit/pull/215) | Read bounded SOLIDWORKS configuration label fields | odinglyn0 | codex/solidworks-config-label-fields → main |
| [#216](https://github.com/TryUniCAD/Kit/pull/216) | Emit bounded SOLIDWORKS configuration sections | odinglyn0 | codex/solidworks-config-section-emission → main |
| [#217](https://github.com/TryUniCAD/Kit/pull/217) | Expose validated SOLIDWORKS rollback mark IDs | odinglyn0 | codex/solidworks-partition-marks → main |
| [#218](https://github.com/TryUniCAD/Kit/pull/218) | Preserve SOLIDWORKS assembly header aliases | odinglyn0 | codex/solidworks-assembly-direct → main |
| [#219](https://github.com/TryUniCAD/Kit/pull/219) | Read saved SOLIDWORKS part views | odinglyn0 | codex/solidworks-saved-part-view → main |
| [#220](https://github.com/TryUniCAD/Kit/pull/220) | Model ordinary SOLIDWORKS assembly Definition streams | odinglyn0 | codex/solidworks-assembly-definition → main |
| [#221](https://github.com/TryUniCAD/Kit/pull/221) | Emit bounded SOLIDWORKS part cache fields | odinglyn0 | codex/solidworks-config-cache-writing → main |
| [#222](https://github.com/TryUniCAD/Kit/pull/222) | Model finite plane-intersection axes | odinglyn0 | codex/kit-portable-plane-axis → main |
| [#223](https://github.com/TryUniCAD/Kit/pull/223) | Audit exact source revisions and preserve decoded CAD feature sets | jdharcourt | feat/decoding-verification-20261121-1314 → main |
| [#224](https://github.com/TryUniCAD/Kit/pull/224) | Catch Python type and steering failures before queue entry | jdharcourt | fix/pr-static-preflight-20261121 → main |
| [#226](https://github.com/TryUniCAD/Kit/pull/226) | feat(solidworks): read bounded configuration annotation frames | odinglyn0 | codex/solidworks-config-annotation-frames-delivery → main |
| [#227](https://github.com/TryUniCAD/Kit/pull/227) | feat(solidworks): read bounded configuration finish helpers | odinglyn0 | codex/solidworks-config-finish-delivery → main |
| [#228](https://github.com/TryUniCAD/Kit/pull/228) | docs(research): record offline blind-boss decoding evidence | jdharcourt | feat/solidworks-deterministic-decode-20261121 → main |
| [#229](https://github.com/TryUniCAD/Kit/pull/229) | fix: decode native saved extrusion edits | jdharcourt | fix/native-feature-verification-20261121 → main |
| [#230](https://github.com/TryUniCAD/Kit/pull/230) | feat(ci): shard windows cli and macos platform checks | jdharcourt | feat/shard-windows-research-20261121 → main |
| [#231](https://github.com/TryUniCAD/Kit/pull/231) | fix(cli): retain offline corpus decoding evidence | jdharcourt | fix/offline-cad-corpus-20261122 → main |
| [#233](https://github.com/TryUniCAD/Kit/pull/233) | Model complete ordinary SOLIDWORKS part configurations | odinglyn0 | codex/solidworks-ordinary-config-graph → main |
| [#234](https://github.com/TryUniCAD/Kit/pull/234) | feat(registry): support directional format names | odinglyn0 | codex/directional-format-registration → main |
| [#235](https://github.com/TryUniCAD/Kit/pull/235) | feat(solidworks): write ordinary editable line-loop boss parts | odinglyn0 | codex/solidworks-blind-part-delivery → main |
| [#241](https://github.com/TryUniCAD/Kit/pull/241) | fix: decode native Fusion circular extents and bounded corner cuts | jdharcourt | feat/deterministic-cad-decode-20261122-1034 → main |
| [#251](https://github.com/TryUniCAD/Kit/pull/251) | feat(ci): shard windows platform process checks | jdharcourt | feat/shard-windows-platform-20261122 → main |
| [#253](https://github.com/TryUniCAD/Kit/pull/253) | fix: refresh project attribution and repair queue failures | jdharcourt | feat/update-readme-20261122-161232 → main |
| [#263](https://github.com/TryUniCAD/Kit/pull/263) | feat(research): publish measured native feature ladder corpus | jdharcourt | feat/deterministic-campaign-20261122 → main |
| [#264](https://github.com/TryUniCAD/Kit/pull/264) | fix(ci): bound queue concurrency and balance runtime shards | jdharcourt | feat/merge-queue-investigation-20261122 → main |
| [#265](https://github.com/TryUniCAD/Kit/pull/265) | fix(fusion): decode unconstrained signed and datum prisms | jdharcourt | fix/native-rectangle-qualification-20261122 → main |
| [#266](https://github.com/TryUniCAD/Kit/pull/266) | docs(ci): record runner cleanup after dequeue | jdharcourt | feat/queue-runner-cleanup-note-20261122 → main |
| [#267](https://github.com/TryUniCAD/Kit/pull/267) | feat(research): retain recovered solidworks ladder evidence | jdharcourt | feat/solidworks-ladder-recovery-20261122 → main |
| [#268](https://github.com/TryUniCAD/Kit/pull/268) | feat(ci): release runners from abandoned queue candidates | jdharcourt | feat/queue-obsolete-run-cleanup-20261122 → main |
| [#269](https://github.com/TryUniCAD/Kit/pull/269) | docs(fusion): investigate remaining rectangle refusals | Stephen316 | codex/fusion-rectangle-refusals → main |
| [#270](https://github.com/TryUniCAD/Kit/pull/270) | fix(solidworks): preserve timestamped principal-plane placement | Stephen316 | codex/solidworks-plane-placement → main |
| [#271](https://github.com/TryUniCAD/Kit/pull/271) | fix(cli): support Windows research supervisor lifecycle | Stephen316 | codex/windows-supervisor → main |
| [#272](https://github.com/TryUniCAD/Kit/pull/272) | feat(research): coordinate shared queues and AI advice | Stephen316 | codex/shared-research-queue → main |
| [#273](https://github.com/TryUniCAD/Kit/pull/273) | feat(research): compare decoded json documents in bulk | Stephen316 | codex/bulk-semantic-comparison → main |
| [#274](https://github.com/TryUniCAD/Kit/pull/274) | feat: publish fresh decimal native placement evidence | jdharcourt | feat/native-placement-decoding-20261123 → main |
| [#275](https://github.com/TryUniCAD/Kit/pull/275) | feat(cli): compare decoded folders and collect exact matches | Stephen316 | codex/bulk-comparison-cli → main |
| [#276](https://github.com/TryUniCAD/Kit/pull/276) | feat(ci): bound shared runners and prioritize merge acceptance | jdharcourt | feat/ci-runner-budget-20261123 → main |
| [#277](https://github.com/TryUniCAD/Kit/pull/277) | docs(cli): add complete command guide to readme | Stephen316 | codex/readme-cli-guide → main |
| [#278](https://github.com/TryUniCAD/Kit/pull/278) | fix(fusion): recover measured signed extrusion depths | jdharcourt | feat/native-feature-campaign-20261123b → main |
| [#279](https://github.com/TryUniCAD/Kit/pull/279) | perf(research): batch pinned corpus reader setup | Stephen316 | codex/pinned-decoder-batches → main |
| [#280](https://github.com/TryUniCAD/Kit/pull/280) | perf: reuse validated Fusion decoder data | Stephen316 | codex/fusion-decoder-efficiency-pr → main |
| [#281](https://github.com/TryUniCAD/Kit/pull/281) | perf(research): measure windows cpu headroom for adaptive workers | Stephen316 | codex/windows-adaptive-ramp → main |
| [#282](https://github.com/TryUniCAD/Kit/pull/282) | perf(research): batch catalogue rescans and reduce group lease checks | Stephen316 | codex/deterministic-decoder-throughput → main |
| [#283](https://github.com/TryUniCAD/Kit/pull/283) | Docs - Add shared decoder Graphify workflow | Stephen316 | codex/graphify-decoders → main |
| [#284](https://github.com/TryUniCAD/Kit/pull/284) | perf: speed up deterministic decoder load and start-up | Stephen316 | codex/decoder-load-speed → main |
| [#285](https://github.com/TryUniCAD/Kit/pull/285) | fix(ci): unblock queue concurrency and acceptance fixtures | jdharcourt | fix/queue-job-concurrency-20261124 → main |
| [#286](https://github.com/TryUniCAD/Kit/pull/286) | perf: cache record layouts within each decode | Stephen316 | codex/cache-record-types → main |
| [#287](https://github.com/TryUniCAD/Kit/pull/287) | fix(ci): release abandoned workflow quality queue lanes | jdharcourt | fix/queue-obsolete-workflow-cleanup-20261124 → main |
| [#288](https://github.com/TryUniCAD/Kit/pull/288) | perf(research): keep solidworks capture and decoding continuous | Stephen316 | codex/solidworks-capture-batching → main |
| [#289](https://github.com/TryUniCAD/Kit/pull/289) | fix(research): isolate solidworks catalogue shutdown | Stephen316 | codex/solidworks-capture-shutdown → main |
| [#290](https://github.com/TryUniCAD/Kit/pull/290) | fix(cli): apply saved catalogue defaults without shell profiles | Stephen316 | codex/desktop-run-defaults → main |
| [#291](https://github.com/TryUniCAD/Kit/pull/291) | fix: orient solidworks catalogue thin walls to the recipe sketch | Stephen316 | codex/solidworks-thin-wall-side → main |
| [#292](https://github.com/TryUniCAD/Kit/pull/292) | fix: recover solidworks catalogue batches and isolate rejected cases | Stephen316 | codex/solidworks-capture-resilience → main |
| [#293](https://github.com/TryUniCAD/Kit/pull/293) | chore(deps): bump astral-sh/setup-uv from 10.3.3 to 10.4.0 | dependabot[bot] | dependabot/github_actions/astral-sh/setup-uv-10.4.0 → main |
| [#294](https://github.com/TryUniCAD/Kit/pull/294) | chore(deps-dev): bump semgrep from 1.185.0 to 1.186.0 | dependabot[bot] | dependabot/uv/semgrep-1.186.0 → main |
| [#295](https://github.com/TryUniCAD/Kit/pull/295) | feat(research): keep solidworks open across capture batches | Stephen316 | codex/solidworks-warm-session → codex/solidworks-capture-batching (stack parent #288) |
| [#297](https://github.com/TryUniCAD/Kit/pull/297) | feat(research): add deterministic SOLIDWORKS and Fusion encoder round trips | Stephen316 | codex/deterministic-encoder-roundtrip → main |
| [#298](https://github.com/TryUniCAD/Kit/pull/298) | fix(research): retain physical provenance for strict Fusion inputs | Stephen316 | codex/deterministic-encoder-admission → main |
| [#300](https://github.com/TryUniCAD/Kit/pull/300) | feat(research): record vendor-authored SOLIDWORKS boss evidence | Stephen316 | codex/solidworks-vendor-boss-admission → main |
| [#302](https://github.com/TryUniCAD/Kit/pull/302) | feat(research): report source-bound SOLIDWORKS sketch ownership | Stephen316 | codex/native-sketch-ownership → main |
| [#304](https://github.com/TryUniCAD/Kit/pull/304) | feat(research): preserve SOLIDWORKS Top annotation round trips | Stephen316 | codex/solidworks-vendor-top-annotation → codex/solidworks-vendor-boss-admission (stack parent #300) |
| [#305](https://github.com/TryUniCAD/Kit/pull/305) | feat(research): persist source-free Fusion writer inputs | Stephen316 | codex/fusion-prepared-encoder-inputs → main |
| [#306](https://github.com/TryUniCAD/Kit/pull/306) | fix(research): apply SOLIDWORKS depth edits in millimetres | Stephen316 | codex/sw-absolute-depth-unit → main |
| [#308](https://github.com/TryUniCAD/Kit/pull/308) | feat(research): preserve SOLIDWORKS document plane visibility intent | Stephen316 | codex/sw-plane-toggle-proof → codex/solidworks-vendor-top-annotation (stack parent #304) |
| [#309](https://github.com/TryUniCAD/Kit/pull/309) | feat(research): preserve exact SOLIDWORKS blind depth intent | Stephen316 | codex/sw-exact-depth-intent → codex/solidworks-vendor-top-annotation (stack parent #304) |
| [#310](https://github.com/TryUniCAD/Kit/pull/310) | docs(research): qualify generated SOLIDWORKS plane visibility | Stephen316 | codex/sw-native-plane-qualification → codex/sw-plane-toggle-proof (stack parent #308) |
| [#311](https://github.com/TryUniCAD/Kit/pull/311) | docs(research): verify exact SOLIDWORKS blind depth natively | Stephen316 | codex/sw-native-depth-qualification → codex/sw-exact-depth-intent (stack parent #309) |
| [#312](https://github.com/TryUniCAD/Kit/pull/312) | feat(research): preserve exact SOLIDWORKS sketch coordinates | Stephen316 | codex/sw-exact-sketch-intent → codex/sw-exact-depth-intent (stack parent #309) |
| [#315](https://github.com/TryUniCAD/Kit/pull/315) | docs(research): verify exact SOLIDWORKS sketch intent natively | Stephen316 | codex/sw-native-sketch-qualification → codex/sw-exact-sketch-intent (stack parent #312) |
| [#316](https://github.com/TryUniCAD/Kit/pull/316) | feat(research): compose exact SOLIDWORKS sketch and presentation | Stephen316 | codex/sw-exact-sketch-presentation → codex/sw-exact-sketch-intent (stack parent #312) |
| [#317](https://github.com/TryUniCAD/Kit/pull/317) | feat(research): generate SOLIDWORKS boss document precision | Stephen316 | codex/sw-composite-unit-precision → codex/sw-exact-sketch-presentation (stack parent #316) |
| [#319](https://github.com/TryUniCAD/Kit/pull/319) | docs(research): verify combined SOLIDWORKS sketch and presentation natively | Stephen316 | codex/sw-native-composition-qualification → codex/sw-exact-sketch-presentation (stack parent #316) |
| [#320](https://github.com/TryUniCAD/Kit/pull/320) | docs(research): verify SOLIDWORKS boss document precision natively | Stephen316 | codex/sw-native-unit-precision → codex/sw-composite-unit-precision (stack parent #317) |
| [#321](https://github.com/TryUniCAD/Kit/pull/321) | feat(research): diagnose the SOLIDWORKS resaved appearance allocator | Stephen316 | codex/sw-resaved-renderer-read → codex/sw-exact-sketch-presentation (stack parent #316) |
| [#322](https://github.com/TryUniCAD/Kit/pull/322) | fix(ci): restore required Python verification on the catalogue branch | Stephen316 | codex/catalogue-base-python-checks → wip/pr158-cad-catalogue-runner (stack parent #168) |
| [#323](https://github.com/TryUniCAD/Kit/pull/323) | feat(research): replay the SOLIDWORKS empty appearance allocator | Stephen316 | codex/sw-empty-appearance-consumer → codex/sw-resaved-renderer-read (stack parent #321) |
| [#324](https://github.com/TryUniCAD/Kit/pull/324) | feat(research): replay the SOLIDWORKS empty cut-list property owner | Stephen316 | codex/sw-empty-cut-property-owner → codex/sw-native-composition-qualification (stack parent #319) |
| [#332](https://github.com/TryUniCAD/Kit/pull/332) | feat(research): compose empty native owners in generated SOLIDWORKS parts | Stephen316 | codex/sw-empty-owners-part-composition → codex/sw-empty-appearance-consumer (stack parent #323) |
| [#334](https://github.com/TryUniCAD/Kit/pull/334) | docs(research): diagnose SOLIDWORKS partition vertex record boundaries | Stephen316 | codex/sw-partition-scan-boundary → codex/sw-empty-owners-part-composition (stack parent #332) |
| [#346](https://github.com/TryUniCAD/Kit/pull/346) | fix(ci): prepare the Linux research CLI report for retirement | usehoplite[bot] | hoplite/pellene-d8f7206c → main |
| [#347](https://github.com/TryUniCAD/Kit/pull/347) | fix(ci): retire the serial Linux research CLI job | usehoplite[bot] | hoplite/pellene-d8f7206c--retire-research-cli → main |
| [#349](https://github.com/TryUniCAD/Kit/pull/349) | chore(deps-dev): bump checkov from 3.4.5 to 3.4.6 | dependabot[bot] | dependabot/uv/checkov-3.4.6 → main |
| [#351](https://github.com/TryUniCAD/Kit/pull/351) | docs(policy): recognize jdharcourt merge authority | jdharcourt | feat/document-jdharcourt-admin-20261126 → main |
| [#352](https://github.com/TryUniCAD/Kit/pull/352) | fix(tests): give transport session descendants the server exit deadline | usehoplite[bot] | hoplite/andros-s818e63f--session-child-wait → main |
| [#353](https://github.com/TryUniCAD/Kit/pull/353) | ci: balance merge-queue jobs across the Kit-linux lanes | usehoplite[bot] | hoplite/lilaia-59618fe9 → main |
| [#354](https://github.com/TryUniCAD/Kit/pull/354) | ci: give Windows research CLI shards their own lanes | usehoplite[bot] | hoplite/lilaia-59618fe9--windows-cli-lanes → main |
| [#355](https://github.com/TryUniCAD/Kit/pull/355) | fix(tests): give provider cleanup children an exit deadline | usehoplite[bot] | hoplite/andros-s818e63f--cleanup-child-wait → main |
| [#356](https://github.com/TryUniCAD/Kit/pull/356) | test(research): cover Windows claim-to-launch latency in rearm and restart fixtures | usehoplite[bot] | hoplite/andros-s818e63f--rearm-flake → main |
| [#357](https://github.com/TryUniCAD/Kit/pull/357) | fix(research): make Windows cleanup, readback and rearm cases deterministic | usehoplite[bot] | codex/windows-flake-determinism → main |
| [#358](https://github.com/TryUniCAD/Kit/pull/358) | ci: poll queue aggregation less often before per-candidate slots | usehoplite[bot] | hoplite/lilaia-59618fe9--queue-agg-polling → main |
| [#359](https://github.com/TryUniCAD/Kit/pull/359) | ci: give each queue candidate its own aggregation slot | usehoplite[bot] | hoplite/lilaia-59618fe9--queue-agg-per-candidate → main |
| [#360](https://github.com/TryUniCAD/Kit/pull/360) | ci: release abandoned CI Agg queue runs in queue cleanup | usehoplite[bot] | ci/cancel-stale-ci-agg → main |
| [#362](https://github.com/TryUniCAD/Kit/pull/362) | ci: give merge-queue candidates two Linux and Windows lane sets | usehoplite[bot] | hoplite/andros-s818e63f--queue-lanes → main |
| [#363](https://github.com/TryUniCAD/Kit/pull/363) | ci: use full enterprise hosted concurrency and merge queue limits | usehoplite[bot] | hoplite/pyrrha-2090c24a → main |
| [#414](https://github.com/TryUniCAD/Kit/pull/414) | fix(review): verify omitted planning views with the trusted generator | jdharcourt | t3/unified-cad-pr-review → main |
| [#415](https://github.com/TryUniCAD/Kit/pull/415) | fix(review): balance approval and keep delayed reviews valid | jdharcourt | fix/reviewer-acceptance-balance-20261129 → main |
| [#421](https://github.com/TryUniCAD/Kit/pull/421) | fix(review): retain sanitized diagnostics across source assessment continuation | jdharcourt | fix/review-coverage-continuation-20261130 → main |
| [#422](https://github.com/TryUniCAD/Kit/pull/422) | fix(review): resume unfinished source assessment | jdharcourt | fix/review-execution-20261130-3 → main |
| [#423](https://github.com/TryUniCAD/Kit/pull/423) | fix: isolate account reviews across fifteen credential slots | jdharcourt | fix/review-concurrency-pool-20261130 → main |
| [#428](https://github.com/TryUniCAD/Kit/pull/428) | fix: bound review spending across all workers and cache complete context | jdharcourt | fix/review-context-budget-20261130 → main |
| [#429](https://github.com/TryUniCAD/Kit/pull/429) | fix: stop reviews early to leave spending headroom | jdharcourt | fix/review-budget-verification-20261130 → main |
| [#430](https://github.com/TryUniCAD/Kit/pull/430) | fix(review): cap reviews at $1 and daily spend at $40 with budget comments | jdharcourt | fix/reviewer-budget-limits-20261130 → main |
| [#431](https://github.com/TryUniCAD/Kit/pull/431) | fix(review): reduce cached-context cost with larger bounded source pages | jdharcourt | fix/review-source-pages-20261130 → main |
| [#433](https://github.com/TryUniCAD/Kit/pull/433) | fix(review): bootstrap authorized 120 cent allowance | jdharcourt | fix/review-budget-bootstrap-20261130 → main |
| [#436](https://github.com/TryUniCAD/Kit/pull/436) | fix(review): bound execution and publish failed requests | jdharcourt | fix/review-execution-deadline-20261201 → main |
| [#443](https://github.com/TryUniCAD/Kit/pull/443) | fix(review): raise shared daily budget to $100 | jdharcourt | fix/review-daily-budget-100-20261201 → main |
| [#444](https://github.com/TryUniCAD/Kit/pull/444) | fix(review): approve completed 5/5 scoped changed-code reviews | jdharcourt | fix/scoped-five-star-approval-20261201 → main |
| [#448](https://github.com/TryUniCAD/Kit/pull/448) | fix(ci): catch queue regressions before enrollment and shorten shards | jdharcourt | fix/queue-failures-20261201 → main |
| [#450](https://github.com/TryUniCAD/Kit/pull/450) | chore(deps): bump actions/create-github-app-token from 2.2.2 to 3.4.0 | dependabot[bot] | dependabot/github_actions/actions/create-github-app-token-3.4.0 → main |
| [#452](https://github.com/TryUniCAD/Kit/pull/452) | chore(deps-dev): bump semgrep from 1.186.0 to 1.187.0 | dependabot[bot] | dependabot/uv/semgrep-1.187.0 → main |
| [#453](https://github.com/TryUniCAD/Kit/pull/453) | fix(ci): overlap queue scans and catch policy failures earlier | jdharcourt | fix/ci-speed-20261203 → main |
| [#454](https://github.com/TryUniCAD/Kit/pull/454) | fix(research): repair scene probing and optimized verification | jdharcourt | fix/codeql-quality-20261203 → main |
| [#455](https://github.com/TryUniCAD/Kit/pull/455) | fix(review): prioritize important code within scoped budgets | jdharcourt | fix/adaptive-review-budget-20261203 → main |
| [#456](https://github.com/TryUniCAD/Kit/pull/456) | fix(ci): expand native queue execution to eight balanced shards | jdharcourt | fix/ci-platform-fanout-20261203 → main |
| [#458](https://github.com/TryUniCAD/Kit/pull/458) | docs(ci): measure pr and merge-queue timing | jdharcourt | feat/ci-timing-probe-20261203 → main |
| [#537](https://github.com/TryUniCAD/Kit/pull/537) | feat: optimise decoding research and reuse Fusion indexes | Stephen316 | codex/decoding-optimisations → main |
| [#538](https://github.com/TryUniCAD/Kit/pull/538) | feat(research): keep SOLIDWORKS capture ahead of AI repairs | Stephen316 | codex/solidworks-capture-priority → codex/remaining-research-consolidation (stack parent #536) |
| [#539](https://github.com/TryUniCAD/Kit/pull/539) | fix(research): recover native batch reports and isolate tooling repairs | Stephen316 | codex/solidworks-reader-recovery → codex/solidworks-capture-priority (stack parent #538) |
| [#540](https://github.com/TryUniCAD/Kit/pull/540) | fix(research): wait for shared repair ownership | Stephen316 | codex/shared-repair-wait → codex/solidworks-reader-recovery (stack parent #539) |
| [#546](https://github.com/TryUniCAD/Kit/pull/546) | feat(research): diagnose constrained sketch promotion boundary | Stephen316 | codex/sketch-state-contract → main |
| [#547](https://github.com/TryUniCAD/Kit/pull/547) | feat(research): register retained sketch identity readback | Stephen316 | codex/sketch-identity-executable → codex/sketch-state-contract (stack parent #546) |
| [#548](https://github.com/TryUniCAD/Kit/pull/548) | fix(research): retain investigator progress across upgrades | Stephen316 | codex/investigator-lifecycle-context → codex/investigator-operator-boundary (stack parent #545) |
| [#549](https://github.com/TryUniCAD/Kit/pull/549) | feat(research): register independent sketch creation order controls | Stephen316 | codex/sketch-creation-order-controls → codex/sketch-identity-executable (stack parent #547) |
| [#550](https://github.com/TryUniCAD/Kit/pull/550) | feat(research): correlate measured sketch identity observations | Stephen316 | codex/sketch-identity-correlation → codex/sketch-identity-executable (stack parent #547) |
| [#551](https://github.com/TryUniCAD/Kit/pull/551) | feat(research): capture explicit native sketch owner scope | Stephen316 | codex/native-sketch-owner-scope → codex/sketch-creation-order-controls (stack parent #549) |
| [#552](https://github.com/TryUniCAD/Kit/pull/552) | fix: default research workers to maximum capacity | Stephen316 | fix/max-default-workers → main |
| [#553](https://github.com/TryUniCAD/Kit/pull/553) | feat: run catalogue decoders in parallel by default | Stephen316 | feat/parallel-default-decoder → main |
| [#554](https://github.com/TryUniCAD/Kit/pull/554) | fix(research): acquire evidence before retrying saved repairs | Stephen316 | codex/automatic-evidence-retry → codex/investigator-lifecycle-context (stack parent #548) |
| [#555](https://github.com/TryUniCAD/Kit/pull/555) | feat: add live progress and streamline README | Stephen316 | codex/readme-live-progress → main |
| [#556](https://github.com/TryUniCAD/Kit/pull/556) | feat: synchronize decoder workflow categories in projects | Stephen316 | feat/project-decoder-statuses → main |
| [#557](https://github.com/TryUniCAD/Kit/pull/557) | fix: reject incomplete decoder runtimes before dispatch | Stephen316 | fix/runtime-metadata-preflight → codex/automatic-evidence-retry (stack parent #554) |
| [#558](https://github.com/TryUniCAD/Kit/pull/558) | Docs - Add UniCAD repository banner | Stephen316 | docs/unicad-repository-banner → main |
| [#559](https://github.com/TryUniCAD/Kit/pull/559) | feat(research): retain solidworks startup diagnostics | Stephen316 | codex/solidworks-startup-observability → main |
| [#560](https://github.com/TryUniCAD/Kit/pull/560) | fix(solidworks): admit structurally empty property owners | Stephen316 | codex/solidworks-empty-property-owner → main |
| [#561](https://github.com/TryUniCAD/Kit/pull/561) | fix(research): retain sqlite transactions through contention | Stephen316 | codex/controller-ledger-contention → codex/automatic-evidence-retry (stack parent #554) |
| [#562](https://github.com/TryUniCAD/Kit/pull/562) | fix(research): reuse verified windows artifacts | Stephen316 | repair/catalogue-deadline-sol → main |
| [#563](https://github.com/TryUniCAD/Kit/pull/563) | Remove vendor decompilation listing | Stephen316 | t3/remove-vendor-decompile → main |
| [#564](https://github.com/TryUniCAD/Kit/pull/564) | fix(research): recover owned routine shutdown safely | Stephen316 | fix/solidworks-routine-shutdown → main |
| [#565](https://github.com/TryUniCAD/Kit/pull/565) | fix(research): drive exact recipe circle diameters | Stephen316 | fix/recipe-circle-driving-20261210 → main |
| [#566](https://github.com/TryUniCAD/Kit/pull/566) | fix(research): combine shutdown recovery and exact circle driving | Stephen316 | codex/combined-shutdown-circle-20261210 → main |
| [#567](https://github.com/TryUniCAD/Kit/pull/567) | fix(research): restore capture guard around live supervisor | Stephen316 | codex/guard-restore-20261210 → main |
| [#568](https://github.com/TryUniCAD/Kit/pull/568) | feat(research): select generated capture hosts with serial fallback | Stephen316 | codex/parallel-capture-host → main |
| [#569](https://github.com/TryUniCAD/Kit/pull/569) | fix(research): initialize generated cohort counts before publication | Stephen316 | codex/guard-refill-recovery → codex/parallel-capture-host (stack parent #568) |
| [#570](https://github.com/TryUniCAD/Kit/pull/570) | fix(research): select revolution axes and retain three-worker fallback | Stephen316 | codex/revolve-axis-selection → main |
| [#571](https://github.com/TryUniCAD/Kit/pull/571) | fix(research): preserve outward revolve walls and exact edits | Stephen316 | codex/revolve-thin-roundtrip → codex/revolve-axis-selection (stack parent #570) |
| [#572](https://github.com/TryUniCAD/Kit/pull/572) | feat(research): gate capture variants and schedule boundary canaries | Stephen316 | t3/guard-auto-gate → codex/revolve-axis-selection (stack parent #570) |
| [#573](https://github.com/TryUniCAD/Kit/pull/573) | feat(research): admit seven capture workers from measured memory | Stephen316 | codex/future-seven-capture-20261210 → codex/revolve-axis-selection (stack parent #570) |
| [#574](https://github.com/TryUniCAD/Kit/pull/574) | fix(research): record why typed revolve cuts return null | Stephen316 | codex/revolve-cut-failure-probe → main |
| [#575](https://github.com/TryUniCAD/Kit/pull/575) | fix(research): isolate resident reader claim cancellation | Stephen316 | t3/reader-claim-recovery → main |
| [#576](https://github.com/TryUniCAD/Kit/pull/576) | fix(research): select measured passing successor recipes | Stephen316 | t3/guard-cohort-selection-fix → codex/future-seven-capture-20261210 (stack parent #573) |
| [#577](https://github.com/TryUniCAD/Kit/pull/577) | feat(research): gate worker ceiling recovery on pinned evidence | Stephen316 | codex/ceiling-recovery-20261210 → t3/guard-cohort-selection-fix (stack parent #576) |
| [#578](https://github.com/TryUniCAD/Kit/pull/578) | feat(research): retain passive owned ROT attach diagnostics | Stephen316 | codex/rot-attach-diagnostics-20261210 → codex/ceiling-recovery-20261210 (stack parent #577) |
| [#579](https://github.com/TryUniCAD/Kit/pull/579) | feat(research): coordinate guard custody at cohort boundaries | Stephen316 | codex/custody-handshake-20261210 → codex/ceiling-recovery-20261210 (stack parent #577) |
| [#580](https://github.com/TryUniCAD/Kit/pull/580) | feat(research): record passive supervisor lease timing | Stephen316 | codex/stale-lease-diagnostics → main |
| [#581](https://github.com/TryUniCAD/Kit/pull/581) | fix(research): preserve written edit binary64 values | Stephen316 | codex/written-edit-roundtrip-sol → main |
| [#582](https://github.com/TryUniCAD/Kit/pull/582) | feat(research): classify startup retries and recover serial ceilings | Stephen316 | codex/known-signature-recovery-20261210 → main |
| [#583](https://github.com/TryUniCAD/Kit/pull/583) | docs(research): compare verified P03 reopen modes | Stephen316 | codex/reopen-mode-evidence-20261211 → main |
| [#584](https://github.com/TryUniCAD/Kit/pull/584) | Verify a sampled routine capture in a later SOLIDWORKS process | Stephen316 | research/deferred-capture-edit → main |
| [#585](https://github.com/TryUniCAD/Kit/pull/585) | Support batch-owned SOLIDWORKS research rebuild and reopen | Stephen316 | codex/routine-cohort-worker → codex/known-signature-recovery-20261210 (stack parent #582) |
| [#586](https://github.com/TryUniCAD/Kit/pull/586) | feat(research): scope same-process document reopen to new discovery cohorts | Stephen316 | codex/offline-routine-default → main |
| [#587](https://github.com/TryUniCAD/Kit/pull/587) | feat(research): prestart fresh SOLIDWORKS catalogue processes | Stephen316 | codex/solidworks-standby-pool → main |
| [#588](https://github.com/TryUniCAD/Kit/pull/588) | Stage known startup recovery for the discovery capture guard | Stephen316 | codex/known-recovery-default → main |
| [#589](https://github.com/TryUniCAD/Kit/pull/589) | fix(deps): bump astral-sh/setup-uv from 10.4.0 to 10.4.2 | dependabot[bot] | dependabot/github_actions/astral-sh/setup-uv-10.4.2 → main |
| [#590](https://github.com/TryUniCAD/Kit/pull/590) | fix(deps): bump github/codeql-action/upload-sarif from faaa5d804fc648d0fdb28822a8e36cf7d0a6132c to ff2f1c621b7f889edc0d3c761ac2e6a3f8cdb0dd | dependabot[bot] | dependabot/github_actions/github/codeql-action/upload-sarif-ff2f1c621b7f889edc0d3c761ac2e6a3f8cdb0dd → main |
| [#591](https://github.com/TryUniCAD/Kit/pull/591) | fix(deps-dev): bump checkov from 3.4.11 to 3.4.14 | dependabot[bot] | dependabot/uv/checkov-3.4.14 → main |
| [#592](https://github.com/TryUniCAD/Kit/pull/592) | fix(deps-dev): bump cyclonedx-bom from 9.0.0 to 9.0.2 | dependabot[bot] | dependabot/uv/cyclonedx-bom-9.0.2 → main |
| [#593](https://github.com/TryUniCAD/Kit/pull/593) | fix(deps-dev): bump black from 26.10.1 to 26.12.0 | dependabot[bot] | dependabot/uv/black-26.12.0 → main |
| [#594](https://github.com/TryUniCAD/Kit/pull/594) | fix(deps-dev): bump types-pywin32 from 312.0.0.20261122 to 312.0.0.20261202 | dependabot[bot] | dependabot/uv/types-pywin32-312.0.0.20261202 → main |
| [#595](https://github.com/TryUniCAD/Kit/pull/595) | fix(deps-dev): bump semgrep from 1.187.0 to 1.188.0 | dependabot[bot] | dependabot/uv/semgrep-1.188.0 → main |
| [#596](https://github.com/TryUniCAD/Kit/pull/596) | fix(research): recover owned catalogue attachment failures | Stephen316 | codex/catalogue-owned-attach-recovery → main |
| [#597](https://github.com/TryUniCAD/Kit/pull/597) | feat(research): bind the handled sldappu startup fault and reclassify wrongly charged drops | Stephen316 | codex/known-recovery-replay → codex/known-recovery-default (stack parent #588) |
| [#598](https://github.com/TryUniCAD/Kit/pull/598) | fix(research): retain successful startup retry rungs and isolate marketplace settings | Stephen316 | codex/solidworks-startup-bundle → codex/known-recovery-replay (stack parent #597) |
| [#599](https://github.com/TryUniCAD/Kit/pull/599) | feat(research): consolidate sketch identity investigation | Stephen316 | codex/consolidate-sketch-research → main |
| [#600](https://github.com/TryUniCAD/Kit/pull/600) | consolidate research capture and investigator stack | Stephen316 | t3/research-stack-union → main |
| [#601](https://github.com/TryUniCAD/Kit/pull/601) | feat(research): consolidate capture operations and diagnostics | Stephen316 | codex/consolidate-capture-operations → main |
