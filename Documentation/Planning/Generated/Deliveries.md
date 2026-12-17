# Open delivery collision inventory

Observed 2026-12-07; contacts are PR authors, not inferred owners. Refresh live head/base/checks before starting work.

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
| [#467](https://github.com/TryUniCAD/Kit/pull/467) | feat(ci): use lightweight queue acceptance for decoding research | jdharcourt | feat/decoding-research-ci-20261204 → main |
| [#468](https://github.com/TryUniCAD/Kit/pull/468) | feat: run continuous SOLIDWORKS catalogue chunks through kit run | Stephen316 | codex/solidworks-run-batch → codex/solidworks-reader-writer-batching (stack parent #466) |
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
| [#541](https://github.com/TryUniCAD/Kit/pull/541) | feat(research): add a persistent typed tool investigator | Stephen316 | codex/research-investigator → codex/shared-repair-wait |
| [#542](https://github.com/TryUniCAD/Kit/pull/542) | feat(research): expose authenticated local loader queries | Stephen316 | codex/local-loader-evidence → main |
