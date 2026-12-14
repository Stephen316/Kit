<!--
SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin

This SPDX license identifier and copyright notice must not be
removed, altered, or obscured. Doing so is a material breach of
the PolyForm Strict License 1.0.0 and voids all licenses granted
to you under it immediately and permanently.
-->

# Remaining research source union

Accepted main: `218701b09e38ac8832d59273a0183dc17b3a5c55`. Audited integration before documentation: `8b491e7c349fd3750084e3e48e670cee845165f4`.

Task: A08-RemainingResearch. Owner: Stephen316 / Codex /root. No original branch or source head was rewritten. All source heads below are ancestors of the integration; ancestry preserves history and does not by itself prove conflict resolution correctness.

| PR                                                | Pinned head                                | Bounded contribution                                                     |
| ------------------------------------------------- | ------------------------------------------ | ------------------------------------------------------------------------ |
| [#469](https://github.com/tryunicad/kit/pull/469) | `d43502f6970529b786d89791b4acaa0f527af798` | fix(solidworks): preserve midplane extrusion intent                      |
| [#471](https://github.com/tryunicad/kit/pull/471) | `e933fc09abe21ef15384cecf3c44ac7003569311` | fix(research): bind catalogue native source evidence                     |
| [#472](https://github.com/tryunicad/kit/pull/472) | `4d4e495c64fbbf33081bc25cbc68e4814d45547a` | fix(solidworks): consume selected primary extrusion dimension            |
| [#473](https://github.com/tryunicad/kit/pull/473) | `86b3ed1a2aef513c70585378c0cf3fea8cbd3e49` | fix(research): enable native defaults for modern solidworks programmes   |
| [#481](https://github.com/tryunicad/kit/pull/481) | `6caccb0a22556ccfed0c48337b72e4a420288e36` | Group fresh SOLIDWORKS reopens by desktop trial                          |
| [#482](https://github.com/tryunicad/kit/pull/482) | `1eab2f81096dabfb57b2cd505fc85ca08a9b7795` | Cache unresolved catalogue stages and batch sealed reader replay         |
| [#484](https://github.com/tryunicad/kit/pull/484) | `64120e39ca29ad062d8fc189ee8dde0153ec7651` | feat(research): replay retained SOLIDWORKS catalogue archives offline    |
| [#485](https://github.com/tryunicad/kit/pull/485) | `ad4208f406969fbdfbcb47a5a76772c0f73a9f94` | perf(research): reuse native edge measurements and pinned writer decodes |
| [#486](https://github.com/tryunicad/kit/pull/486) | `a9888cd197b80ed9e66aa9a753efcfb3272a9cca` | fix(cli): route desktop trials before catalogue preset defaults          |
| [#497](https://github.com/tryunicad/kit/pull/497) | `fef053f7d7ff3f09fb457c9d734ae4b937fe6042` | fix(solidworks): omit fabricated chamfer termination metadata            |
| [#499](https://github.com/tryunicad/kit/pull/499) | `9d6b4da900b28f7aad90d79024fdbac05b885311` | feat(research): retain measured chamfer qualification composition        |
| [#500](https://github.com/tryunicad/kit/pull/500) | `3628906b6abbf599d50a1b120ea89660a3f9ff69` | docs(research): prepare bounded chamfer semantic controls                |
| [#504](https://github.com/tryunicad/kit/pull/504) | `5a06d57a1cecb0c8261e3bb448b527a232b333d3` | docs: record matched solidworks desktop timing                           |
| [#505](https://github.com/tryunicad/kit/pull/505) | `01acbe0e049d920ee772630088c31a6297317a3a` | research(solidworks): preserve grouped simple-hole decoder findings      |
| [#507](https://github.com/tryunicad/kit/pull/507) | `3b47a663607fa529fae051490aa1f7329f4c931a` | fix(research): retain pending work during sqlite contention              |
| [#511](https://github.com/tryunicad/kit/pull/511) | `c622e43c300007e378ff980758ba1fd1598e12e2` | fix(solidworks): preserve exact metric move coordinates                  |
| [#518](https://github.com/tryunicad/kit/pull/518) | `99b6ceab704050590b8754207d85307c05732a6d` | fix(solidworks): read saved point-distance records and handles           |
| [#522](https://github.com/tryunicad/kit/pull/522) | `16f18fb452d7e37f0aa219bbe7aac99de85d26f1` | feat(research): group unresolved rules for Codex and offline replay      |
| [#523](https://github.com/tryunicad/kit/pull/523) | `655d04093e72710091c0d1a34d46e2d41934bee8` | fix(research): prevent repeated SOLIDWORKS desktop trial failures        |
| [#524](https://github.com/tryunicad/kit/pull/524) | `1b45383eb289d04798e5a1c5440ea29244e59024` | feat: run saved SOLIDWORKS repairs in the automated programme            |
| [#526](https://github.com/tryunicad/kit/pull/526) | `d2f9e04eecd66b01f557d7d4192c288759db57fc` | feat: show expected and actual saved SOLIDWORKS failures to Codex        |
| [#527](https://github.com/tryunicad/kit/pull/527) | `95b8841d2b36a9759bbcd7bdb8fe40fa5c70b0af` | perf: cache and batch saved SOLIDWORKS repair checks                     |
| [#532](https://github.com/tryunicad/kit/pull/532) | `1f0af340429af727f9e3ef18b197140644ed2c91` | feat(research): qualify corrections after reader writer failures         |
| [#533](https://github.com/tryunicad/kit/pull/533) | `3596f0e12090994844727b595f4eceff41346f71` | feat(research): retain continuous reader writer batches                  |
| [#534](https://github.com/tryunicad/kit/pull/534) | `e2e75042e0159636822726ecd6dca6b62aa2a7de` | fix(solidworks): preserve typed intent after independent saved edits     |
| [#535](https://github.com/tryunicad/kit/pull/535) | `008baec24fa6c418eb12c71f690e871ccb839089` | fix(research): retry confirmed owned heap exits after COM worker failure |

## Resolution boundaries

- Current main CI configuration and all eight accepted builders remain intact. Historical integration/runtime prerequisites from #493, #494 and #496 remain present.
- Midplane and primary dimension changes retain accepted offset and secondary-extent attributes. Chamfer null-end omission uses the shared length projection. Saved point-distance and carrier dispatch coexist with current saved plane/thin layouts.
- Canary recovery runs after oracle ownership admission. Busy status 73 remains waiting_application; unsafe native exit uses 75; contract failure remains 74. Ordinary unknown batch failures remain rejected.
- Staged correction qualification and the legacy saved-reader smoke interface are retained. Historical evidence remains bound to its original revision and is not acceptance of this combined revision.
- Process modules receive distinct basenames and helper functions no longer match pytest collection prefixes. Thin-wall regression checks preserve the accepted typed depth and both wall parameter bindings.

## Historical evidence byte verification

All 188 imported evidence files checked match at least one pinned source head byte for byte.

```json
[
  {
    "Path": "re/acceptance/CatalogueDecoderRootCauses/BaselineSdkSources.json",
    "Sha256": "dcb18455e29d9ab77729ae70ad3ce30d89eae8f8dbaf41f29ae059ce7b3e5275",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/acceptance/CatalogueDecoderRootCauses/CandidateSdkSources.json",
    "Sha256": "1e0e95b458e401075e25b6b101fd918cc9499a3e13edf9890ebdf1a3fd8dc336",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/acceptance/CatalogueDecoderRootCauses/Census.json",
    "Sha256": "a52cadfe1d5c5188f44bdbb407d89412385a341bffef39927fd57158cc0dc4b2",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/acceptance/CatalogueDecoderRootCauses/ProcessProof.json",
    "Sha256": "fc6f17b7947c98754f2ce8e6263a37d5d05a98fdd8f2e2886d49f482d56994a3",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/acceptance/CatalogueDecoderRootCauses/RootCauses.json",
    "Sha256": "3f8ea6d04ba2069eac5e25b4e3f7bfc46b613f4da0767e7e89cf4d81e2160392",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/acceptance/CatalogueDecoderRootCauses/SharedSuiteProof.json",
    "Sha256": "13f89843531770e549401c372b624ef4c715f41f784e5d1642816e2427a0268e",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/acceptance/CatalogueFailureCache20261205/FailedArchiveAttempt.json",
    "Sha256": "efc6d8c7912f9972b03af34c6d426b37d790faade68479fd744cc2bfe62c2630",
    "IdenticalSourcePrs": [482]
  },
  {
    "Path": "re/acceptance/CatalogueFailureCache20261205/ProcessSuite.json",
    "Sha256": "bbfe65f644eec9dd5f7a3c98dacce65cd19ed2642e5c8567d401399769e3acfc",
    "IdenticalSourcePrs": [482]
  },
  {
    "Path": "re/acceptance/CatalogueFailureCache20261205/RunSchemaProof.py",
    "Sha256": "776277989aeae77f0eecfc2d2effe26b1fc4de147a4d1dae68295162c80e10ec",
    "IdenticalSourcePrs": [482]
  },
  {
    "Path": "re/acceptance/CatalogueFailureCache20261205/RunStageProof.py",
    "Sha256": "2eb09388c48597dfd7ed34eeb533f09179d97f35c82a8b895c36375d968eb497",
    "IdenticalSourcePrs": [482]
  },
  {
    "Path": "re/acceptance/CatalogueFailureCache20261205/SchemaProof.json",
    "Sha256": "9beba4fb3ff6ec03dbd0f1afe58da9f4451fe01fb020557a524004ebbe36eaf0",
    "IdenticalSourcePrs": [482]
  },
  {
    "Path": "re/acceptance/CatalogueFailureCache20261205/StageProof.json",
    "Sha256": "814161af3d30d52ca3fd59a69de94db60e2d048819190c331c4a367fea643d36",
    "IdenticalSourcePrs": [482]
  },
  {
    "Path": "re/acceptance/FinalProgrammeCandidate20261205/Composition.json",
    "Sha256": "64649b123ae13f1a5db1cd3a85d3f973ec365c57a6406d4ac5cc71679c634c2a",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/FinalProgrammeCandidate20261205/PlanningEvidenceRelocation.json",
    "Sha256": "a7f2b49e0f01587d425d3cfa9fa9d80131a53f59fd7c36f094d6840cbd347b2b",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/FinalProgrammeCandidate20261205/ProcessProof.json",
    "Sha256": "34d4c5b34007dd5b6c910de9b004571d67950fc104e4227aae0d91a1c7aae5e9",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/FinalProgrammeCandidate20261205/RuntimeManifest.json",
    "Sha256": "c63aa8f1d6fcde1306095bf41e19a4ec07ea6cc6baadb2903ecb4b56f05266da",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/RunCompatibilityProof.py",
    "Sha256": "c3b6781fc1f0c622967132bb04f897c8ad974a2828a4ea9a1ad3d6ae2af693aa",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/RunProgrammeProof.py",
    "Sha256": "7384906abc31da37b32210c041295ac3848b7fa979d4d5dcd075ae76e7eb3786",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/SharedSuiteProof.json",
    "Sha256": "3f2de955adbf963d6648d8503134bff4b4a4f57a0d6b1bb957eaad398e4cf1f2",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/Summary.json",
    "Sha256": "f8dee0e143052849d6c6a8126f1919c1ca64d9490c3aec0f53aa31e8da47e5eb",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/TelemetryCleanupProof.json",
    "Sha256": "e87fe1fc5ca5249a43ce120a3d26228d20188b7edde42fcef9f16b1d026bbf35",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/current.json",
    "Sha256": "8e838ce1cc76c585f6591c3ee49670e172f9d75549c1a9501177ae64e20e4333",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/legacy.json",
    "Sha256": "1b4f7bf8428e4281ca32df3065901c40bb82f9561b838a808e669866f4012d65",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ProgrammeRecovery20261205/reused.json",
    "Sha256": "629edc47b0f133adae3063a9a5a739378c9ec61d36d22a4cb6d1597a7914b337",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ReaderWriterSwarm20261201/FusionPlanningQueueIntegration.json",
    "Sha256": "d15d69fe9d9e217a0193b716856af8271f81eb774085b3b0cbe8d8b56489698b",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/ReaderWriterSwarm20261201/SharedPlanningVerification.json",
    "Sha256": "3a41e619fbc6945f5dac34194aec14fb9413111deef53ab2b50a8099b451b64a",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/acceptance/SimpleHoleDecoder/PendingCircleCensus.json",
    "Sha256": "d861198efe26c4179a0eb76831b652036aadaa98615b459c55b82b2f4557b347",
    "IdenticalSourcePrs": [505, 511]
  },
  {
    "Path": "re/acceptance/SimpleHoleDecoder/ProcessProof.json",
    "Sha256": "124694a6b3d07fc6b4982f08fb85d30dd95b6f2045abf367af1ae3867002a668",
    "IdenticalSourcePrs": [505, 511]
  },
  {
    "Path": "re/automation/Acceptance/CatalogueDecoderRootCauses/Census.py",
    "Sha256": "09f3cd6a890353d2a03cd8c8020f4d05865bb63e11820f5bfbf1bb463dc6de98",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/automation/Acceptance/CatalogueDecoderRootCauses/Probe.py",
    "Sha256": "2462e5cf063b6b52acbff6c3780bb9a0564f49087b78a08f60333792c85f5a05",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/automation/Acceptance/CatalogueDecoderRootCauses/README.md",
    "Sha256": "ceca95e02f11fc6dd7eb9816753ce0935a74f6764c232722d8019729583b592c",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/automation/Acceptance/CatalogueDecoderRootCauses/ReadSdk.py",
    "Sha256": "d49bac624e3336e89250b468a30c5ddc8e8b060adb26afe9253e0e6baee6b77f",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/automation/Acceptance/ChamferQualificationComposition/CodeqlRepair.json",
    "Sha256": "5e1fc67a0daf6c0592c09e4caaa209cc67bac2a0c57cfac201a007e0f11f5c05",
    "IdenticalSourcePrs": [499]
  },
  {
    "Path": "re/automation/Acceptance/ChamferQualificationComposition/DeliveryPins.json",
    "Sha256": "ee589fa90e3f5bbaba31cbbb7dad3123c5f078a908cd2b4f444ae3c73e147fc7",
    "IdenticalSourcePrs": [499, 500]
  },
  {
    "Path": "re/automation/Acceptance/ChamferQualificationComposition/NativeAudit.json",
    "Sha256": "0a51c0b7f4b22241f22e6e4c069fcecdea86f199851c32acacc6e2f3e3a4ec33",
    "IdenticalSourcePrs": [499, 500]
  },
  {
    "Path": "re/automation/Acceptance/ChamferQualificationComposition/NativeCommandReceipt.json",
    "Sha256": "a4b8fc381ed0dc368be38ec87a6be5871ea0862fa8eb90b1490f381fff6e50b9",
    "IdenticalSourcePrs": [499, 500]
  },
  {
    "Path": "re/automation/Acceptance/ChamferQualificationComposition/NativePreflight.json",
    "Sha256": "2f547d3b27c07e872f8190929972ae137c4106b1553f4e18c2740fcde5a3d50c",
    "IdenticalSourcePrs": [499, 500]
  },
  {
    "Path": "re/automation/Acceptance/ChamferQualificationComposition/PlanAudit.json",
    "Sha256": "f7621d45f9c3381944602e2aa9ee1802f48bb178859c57b04786ff8c8a54813a",
    "IdenticalSourcePrs": [499, 500]
  },
  {
    "Path": "re/automation/Acceptance/ChamferQualificationComposition/ProcessProof.json",
    "Sha256": "750922ab4425a4337a843e8b5cbb2e7f72574c266292d745c3eb1d326e1b3c9a",
    "IdenticalSourcePrs": [499, 500]
  },
  {
    "Path": "re/automation/Acceptance/ChamferSemanticControls/ProbePlan.json",
    "Sha256": "6b4d66370eb5366a2165b542ca094c2fc003dd38bef9361560b8deee68b9d1dc",
    "IdenticalSourcePrs": [500]
  },
  {
    "Path": "re/automation/Acceptance/ChamferSemanticControls/README.md",
    "Sha256": "3a13f3a1b4160d264abdafee55db245d0652bcbc4e17a5a12bb4286b93fda646",
    "IdenticalSourcePrs": [500]
  },
  {
    "Path": "re/automation/Acceptance/DesktopReaderWriter20261205/TrialCohortProcess.py",
    "Sha256": "47ae1830c52e0b47a95ed285498f594fd2c5b6d6ba654c866d5f5c6171690040",
    "IdenticalSourcePrs": [
      481, 485, 497, 499, 500, 504, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/DesktopWriterReuse/CompareWriter.py",
    "Sha256": "5e4ac0f285e1e232e001aa1ff4bb3df8fc869b62cdc44d99355b370335209d7f",
    "IdenticalSourcePrs": [
      485, 497, 499, 500, 504, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/DesktopWriterReuse/FairComparison.json",
    "Sha256": "29e1f85f25689ab59e9601a6ed368107c25d006e08a0736ff76e496090185e99",
    "IdenticalSourcePrs": [504]
  },
  {
    "Path": "re/automation/Acceptance/DesktopWriterReuse/Measured.json",
    "Sha256": "1b822d7cc37bd1195789cb41906936ba0e42c6e862df11781d4ccbf0a1e048de",
    "IdenticalSourcePrs": [
      485, 497, 499, 500, 504, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/FilletQualificationComposition/DeliveryCompatibilityProof.json",
    "Sha256": "d60950e4b0c20c49e249c1bc84a968de99a583828ce6fecdb52c2ab33e5a6157",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/FilletQualificationComposition/NativeAudit.json",
    "Sha256": "aa035f2b8a530d31becb21bfde28043efc4f313c23b4c2753048667725a6f510",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/FilletQualificationComposition/NativeCommandReceipt.json",
    "Sha256": "0202a350e9eb699af10f076a954d5b3d114392b08782676d0172a41a59fe1ed3",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/FilletQualificationComposition/NativePreflight.json",
    "Sha256": "a1af6f671fb7bebc34a9b404572ec7749ca6c832d80a518b05618913776f4fd1",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/FilletQualificationComposition/PlanAudit.json",
    "Sha256": "d6c15f95e8338e895b44b0514169f8e3b87b9c6a621f54d4514e480436cff1b9",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/FilletQualificationComposition/ProcessProof.json",
    "Sha256": "e40e5952606b9381e1068a193df42ecf38e4c39ed3f65785f5f938dbb60d3af7",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/FilletQualificationComposition/SourcePins.json",
    "Sha256": "6492e162766deac1cbaacdc0110b1916d2c7f69ee2623b9f7215e90ecff13dca",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/MoveBodyDecode/EvidenceGroups.json",
    "Sha256": "f8e7b79a0915552e8434e90de8a9f37a672ea5add16f796db8c7d2cc43fae657",
    "IdenticalSourcePrs": [511]
  },
  {
    "Path": "re/automation/Acceptance/MoveBodyDecode/GroupFindings.py",
    "Sha256": "0f73e83e3d36ebfd506e48c5bb3e16ca31331b5422bc92f8b4ca2e9edd1b41f3",
    "IdenticalSourcePrs": [511]
  },
  {
    "Path": "re/automation/Acceptance/MoveBodyDecode/ProcessProof.json",
    "Sha256": "074f1c4b55bcbd79ca91791f369362dd048a6f2ca0ddd8c9fe460e849c28e7e7",
    "IdenticalSourcePrs": [511]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/.gitattributes",
    "Sha256": "705fd4d6451a31d36b3df7de96f83f30ac976c9b4a6d1e51671d8e2f33e2d0da",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/CheckDiskFloor.py",
    "Sha256": "cc5772fabe79eb8a51013c15a52971762d0f987914842742fad7b5d115756a69",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/DiskGuardProof.json",
    "Sha256": "bb3b7544f85505194f080279ce8a2e28b29a634bc3a09c1b84bcebb753b784fa",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/Failure.json",
    "Sha256": "6e82d7b42793abd383c34649d6a56ee9e896ebd640ab669255eb5a6d55e21499",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/Lifetime.json",
    "Sha256": "510378d6e9675fcfc012e29cc37c72afa6c51a32f20dc5705b9dbc7114898727",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/Peer.py",
    "Sha256": "356f3f872ee16bb106074d27d6c9a085315d5425a69fafd2616836cd421654ef",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/ProcessProof.json",
    "Sha256": "f6ecd35f2f14fc99c062f9eb782311aef622bbcb659edffbaa44b7202e44dbb0",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/Request.json",
    "Sha256": "4d9ae1bcf968b1202cdfe1f49d54fb7a9a7285c5bca47099453ff775c64c8d90",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/RunProof.py",
    "Sha256": "f3cfc01376e064332ffe4d7b52c1dc52930c31faad7d2baecc0f0bcc50c8d413",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/NativeHeapFailure20261207/WorkerTrace.txt",
    "Sha256": "2b48e5aba2046d8199ea6e4946ba957c5e4b164e9a838175faeb9d9dc5c2c6c5",
    "IdenticalSourcePrs": [535]
  },
  {
    "Path": "re/automation/Acceptance/ProgrammeRecovery20261205/CheckpointContract.md",
    "Sha256": "129d40373f7ea0ff0235aceb96c99b7611793abd9d5e6a64869046ba2c5eb901",
    "IdenticalSourcePrs": [
      497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/.gitattributes",
    "Sha256": "705fd4d6451a31d36b3df7de96f83f30ac976c9b4a6d1e51671d8e2f33e2d0da",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-0-detail.json",
    "Sha256": "a90a5f4c31ff1c51c2423c99527714a04c5fbbd3248c919e63f404f2effd7d56",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-0-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-1-detail.json",
    "Sha256": "2f3a2995a483e19dc753d45a02789cab60dda433c170c57e233f486f9deb3fd4",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-1-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-2-detail.json",
    "Sha256": "b34b3a9ca83d75a75ae550c340ae4273da9717733964cbaed1701f32e78ba569",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-2-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-3-detail.json",
    "Sha256": "27ee3179934421ac1974af3bc783fb7e852fb0d7ac463e1dd82780398df6827e",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-3-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-4-detail.json",
    "Sha256": "ee0ce353fc47c16bcdb2fc4b21f20817f13604c275bb79d94335b8a0c09e8c09",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-4-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-5-detail.json",
    "Sha256": "5195cf697a1382fb3dcbf516ad82fce6e4480a04ed0cffc603854160499872ec",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-5-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-6-detail.json",
    "Sha256": "712f04b3637ea95eff3fb70e1d440d82b4e7bcfee1c4d15dc4e5e9681ef01230",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-6-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-7-detail.json",
    "Sha256": "62f597f2aaa3586d3d980a77ab286316de33b60e7f6c5405fa0544467016648b",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/case-7-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/control-after.json",
    "Sha256": "8759dd808dadfa569ccdefae806b194b03dedcbac35a2a55c8e2e71c5d0bd4de",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.Evidence-zxrsyqfv/control-before.json",
    "Sha256": "849043a5060c48bf9a54c5d3dd8af44976748965ce469ce5f3d0d9bc7040603c",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Batch001/NativeVerification.json",
    "Sha256": "fbda708395d616d2daf32a1a3011f90a63ca0439b97557b85cf93a5ce8eb410f",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/BatchResult.json",
    "Sha256": "5797dfadf1de6d931354b211830bf799d42fac4414c672e63ba35476613745fd",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/CorrectionResult.json",
    "Sha256": "d95154d2aa22aaec4b0c48bcd841800f7e7e2c08ab3c9253ab3b39f57be77b9d",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Deployment.json",
    "Sha256": "dbf4a9100d2cbdcc5df1d07da21d727b711b95234b5560c8622e3ea47e3ce2fc",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Failure.json",
    "Sha256": "278d3af7174c97012b23d547f29441306111c401f5863df01e462e188d282c7b",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Verification.json",
    "Sha256": "187407287cc0b3c068d83f8d1b20c874452de9688b83d995775d15fb92269ab7",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeCarrierCandidate.patch",
    "Sha256": "0d365b6a3835f8c32ed3c8d17439bdf26ac3884a8120a4141c4542cfb057d481",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeCarrierCorrection.json",
    "Sha256": "e443f25dc604941076c1b7e2514999e4002a3c59e44360aea1ef295a75c1a909",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeCarrierInference.json",
    "Sha256": "6b9ce6f0288b4ac31623bd463342717a6e741d0e711760cb56edae1ee1ef2b03",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/NativeCarrierRequest.json",
    "Sha256": "8e3ab1f2190221ea6c57d421c97ad6ac40cbcd770312082ff677f8d8108d895e",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/PreparedWriterProbe.json",
    "Sha256": "b9d1c88cbb306182c65d52aeb697d1bc58d7c53eaab8b91b4d3ec36f82944ec7",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterCorrection20261207/SavedEditFailure.json",
    "Sha256": "24a35029da2cf981982dc58a89b9884de4fcf690e19d12110ee9afd1199b3b52",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/.gitattributes",
    "Sha256": "705fd4d6451a31d36b3df7de96f83f30ac976c9b4a6d1e51671d8e2f33e2d0da",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/BatchResult.json",
    "Sha256": "26da42f5d1672d56dcb55410f545f809e63481a2e057886bb20070954922a89f",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/Deployment.json",
    "Sha256": "09d8d1e6f9014eb0b17a2658b5e5a16b56bc7899bdc000a602c201464374fab7",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/Failure.json",
    "Sha256": "412af8f932169e9ccc862283dcba4edf7829c3fac5c122c3d32bb33ea870591e",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-0-detail.json",
    "Sha256": "5e685f3aee01fd048e01230559c586866bb63b7650ec13bce45fcf2be5d8378f",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-0-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-1-detail.json",
    "Sha256": "e51d7a791b673e151ef3a9e279e50ba9f85455b3e4d5caf6d28e51a48bbc145a",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-1-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-2-detail.json",
    "Sha256": "9745edd8250c36cf993d5b8611777c688a3151680e89e6f81b2ec07d03a1a9dd",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-2-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-3-detail.json",
    "Sha256": "f9c436a4a1d9b8a6663508072ab15069561c9e3e2c035562ca13510b56e90a42",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-3-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-4-detail.json",
    "Sha256": "cbb81f72a53caca94bc3cbde36e2a45e786d3469aeee170451bce1680d227f85",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-4-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-5-detail.json",
    "Sha256": "f6cdcb85e02a9893402a02f71d467b9b7c57e626ba6d667974066db7d1889f99",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-5-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-6-detail.json",
    "Sha256": "8b8648ca38f3bd6295864c2af6f0e60780e88c180ce58a365e5659104d7a7e12",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-6-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-7-detail.json",
    "Sha256": "6247d376ae16408a1526c7b8acbd8c8dcae74f238a688ac325c2d4fe99394daa",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/case-7-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/control-after.json",
    "Sha256": "ff01b1023b64989c72a79ba22792209621c733053f69b713772c5b41f913d618",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.Evidence-ad_x3nrg/control-before.json",
    "Sha256": "5440d06160e85fc66f3a890cfcf4c6d52e1d7e8152c3f07d2b1e3b84a68fa117",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/Batch001/NativeVerification.json",
    "Sha256": "58ee81188f27c6126c528934df6d0dbc22f2635add996c27c15ed9147710e974",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/NativeAcceptance/BatchResult.json",
    "Sha256": "d436c373dd97fa3b013166b4084bc2494d07951b592aad07c76c03199dd4183a",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/Result.json",
    "Sha256": "db7691772b73b15437e119aafdcbd6c21cb6734650dafbd0543a1595aa7d20a1",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/reader-inference/Result.json",
    "Sha256": "be86c716e28466294f3db7e98fff9aaa88e61146a9dbe3f095923869532cdfba",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/reader-inference/Trigger.json",
    "Sha256": "cc4a25f85c4ac340f2c5ba07c4bd1c0fdc2041109b1eb373e76e22172652e7f2",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/reader-request.json",
    "Sha256": "1b82427b1ce27c61f28c9547d926936128f3a4f58328c6213148e964513126c3",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001/CodecCorrection/reader.patch",
    "Sha256": "6d906f73943997c2ff1988cba74c2c0d1f938dbda56edeced7047baa6a633b5d",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000001Receipt.json",
    "Sha256": "0859e031e79d825f679e9d40a2aa5f4314a6e57da80742471de6b3a503db02f7",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-0-detail.json",
    "Sha256": "7843b7b86b1fec06f132d4437aac37c6bbe0f3fb2afa6c0bcb2449116427ba25",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-0-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-1-detail.json",
    "Sha256": "50967fe77e4cb4e058fdbd9dbf3ccb25a4e56ce797094215c69412f57002f27e",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-1-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-2-detail.json",
    "Sha256": "8d86f7ccc8cc8930e669693ba0a61ac84e715b2417667b136935b291df2c065a",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-2-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-3-detail.json",
    "Sha256": "a62693611bf17f82f10ec0d1540c60349ad552bfd387f4f68a1279d01305ed5a",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-3-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-4-detail.json",
    "Sha256": "d35f3ea017a086d72487897642388e9063c3aaabb4a07e25cb8f7fc37bffe46b",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-4-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-5-detail.json",
    "Sha256": "53b02b3a74522ae5c5ea08ac9672ddff64b7bf70e25558374ad365c5b2d54a08",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-5-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-6-detail.json",
    "Sha256": "3ff017dddec8659a9e10e0077a0e949313065d95e59e873db81cd53aacb963a2",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-6-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-7-detail.json",
    "Sha256": "a987d81099e618e9326e8fbb0915558b9a175e15b14880db6cc0c6abf08af67e",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/case-7-gaps.json",
    "Sha256": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/control-after.json",
    "Sha256": "d802f028d86c35ba2abb6fb276f30cf8e3dc1e97898b652501a61d11f4e2a43f",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.Evidence-v2734d69/control-before.json",
    "Sha256": "0c85514059f68dc1701a390be451538dffe5e5ed82ea2296aac22d6bbbbcb776",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/Batch001/NativeVerification.json",
    "Sha256": "9ca64118832ab47e70eb8c67ec938353e785aea57f7ed2bdef64f1c9c455b401",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002/BatchResult.json",
    "Sha256": "3789e62b754457ebcf89a2e895285f336f1554d32f203599f7dc4f217d73a354",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Batch000002Receipt.json",
    "Sha256": "bd1b9d42c20fc4eb99a5adaf6db66b1c8374c7a515f2c5f9e1338a1d817e9f3f",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/CorrectionPlan.json",
    "Sha256": "a5e37ad46bfe26b5da71271db074312bfba9eb9698386122021a5e17de194dba",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/DesktopProgrammeActive.json",
    "Sha256": "35efdd4436ce18e6f7db3941594ffef027809a5596dd70285e6e3b0090b8b94e",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/DesktopProgrammePlan.json",
    "Sha256": "19a2fa74baddafd8475e7e5a95496ddddbf75e3f81a726680c4281a2b86207fa",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/DesktopProgrammeResult.json",
    "Sha256": "98ffbcd6de77dd157f306a508c2800d81fb7b87126c78a2fcece2b4464caba80",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/DesktopProgrammeRuntime.json",
    "Sha256": "8e7f5b31cdb5881dc9f1a0c744cfe9ad9943f7bd0d33f5821819814bd9c2337d",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Preparation.json",
    "Sha256": "e9cf484e87a1dbdf48ee3d7bbf27f6a37b94e3d3ca7c00f7de05dd8824002f79",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Proof.json",
    "Sha256": "b07ac51393fbe20019fa02e0aaf04636d7edcac3f625ba3c5ee310481e3781a8",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterLiveCorrection20261207/ReaderRequest.json",
    "Sha256": "1b82427b1ce27c61f28c9547d926936128f3a4f58328c6213148e964513126c3",
    "IdenticalSourcePrs": [532]
  },
  {
    "Path": "re/automation/Acceptance/ReaderWriterSwarm20261201/PlanningVerification.json",
    "Sha256": "acc7c862f17b37bf7ac50ddf328caef056a6e790ea2342a5bf652f9ce3ec47c2",
    "IdenticalSourcePrs": [
      482, 497, 499, 500, 505, 511, 518, 522, 523, 524, 526, 527
    ]
  },
  {
    "Path": "re/automation/Acceptance/SimpleHoleDecoder/Diagnose.py",
    "Sha256": "91b56a943a09e4d9e672f8fa9227be7d20b5e587aa1e29c9d9c632b2adc91407",
    "IdenticalSourcePrs": [505, 511]
  },
  {
    "Path": "re/automation/Acceptance/SimpleHoleDecoder/README.md",
    "Sha256": "a5b7ebff50ca2fe3d968183e0396ee3c9e69c4a7cbab8e704e059bfbb6fdf488",
    "IdenticalSourcePrs": [505, 511]
  },
  {
    "Path": "re/automation/Acceptance/SketchG2Decode/Findings.md",
    "Sha256": "948058eb9d51f1e15ceb957e9d34d990c96ad733c3d0d1ad44db558a50deb508",
    "IdenticalSourcePrs": [518]
  },
  {
    "Path": "re/automation/Acceptance/SketchG2Decode/Inputs.py",
    "Sha256": "c153e51fedbaccbe59671acf939c932da08f61260ccac63b1fac554e6e66a505",
    "IdenticalSourcePrs": [518]
  },
  {
    "Path": "re/automation/Acceptance/SketchG2Decode/Probe.py",
    "Sha256": "a57de4635f2bfb338f54a42ba95cae43cf9bbaad1d05083684fd092f57b31ebd",
    "IdenticalSourcePrs": [518]
  },
  {
    "Path": "re/automation/Acceptance/SketchG2Decode/ProcessProof.json",
    "Sha256": "1d4fc5aaeaae9ba936fdf086056be19ebdf2f1fc34401180861c3ebf6e7aa465",
    "IdenticalSourcePrs": [518]
  },
  {
    "Path": "re/automation/Acceptance/SketchG2Decode/ReadSdk.py",
    "Sha256": "67dfcd62b2b05670c502fba162f8614e5619fc043310e512888e2702609cb691",
    "IdenticalSourcePrs": [518]
  },
  {
    "Path": "re/automation/Acceptance/SketchG2Decode/Refusals.py",
    "Sha256": "c2c44746b48d33c02676cbd012022ea634ce6597508cc9bdfbcb8286dcdaf325",
    "IdenticalSourcePrs": [518]
  },
  {
    "Path": "re/automation/Acceptance/SketchG2Decode/Task.json",
    "Sha256": "2a7690ef9944800ae79a59ce982b4eddc857d640e2fbf4b75d29d87053020ab1",
    "IdenticalSourcePrs": [518]
  },
  {
    "Path": "re/solidworks/DecoderFindings/AbsentTerminationMetadata.md",
    "Sha256": "23dd880467093c8bbb450d006ecf7525b0832dbf94444892fa106c502685ff97",
    "IdenticalSourcePrs": [497, 505, 511, 518]
  },
  {
    "Path": "re/solidworks/DecoderFindings/SimpleHoleAmbiguousDimensions.md",
    "Sha256": "5d7a5d4a1889ff3ac08c46c99b0a4410d9e0c94f2edff21c828dfc50fa29c4ab",
    "IdenticalSourcePrs": [505, 511]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/.gitattributes",
    "Sha256": "6c00e4c789ef4411a5284dd886d949bc013d164804a96683e93cd2523aecde12",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case00.SLDPRT",
    "Sha256": "229b1a12424a2156d4f8f130f702c0c63b7806e980dccaafb75ff7482cb568dd",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case00.json",
    "Sha256": "4950e1bb66e3ae3740b461dbe396350dd73bd7725b94ab055051c4d32f9485c5",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case01.SLDPRT",
    "Sha256": "b83acc6d30a3e5dff8025e20d91f190fff15ef9dc7d46b9b79875f6456d2691e",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case01.json",
    "Sha256": "6af5630271b10a696657705c9defc3406108f27220eb1b5b5447c20b0ad7291e",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case02.SLDPRT",
    "Sha256": "d6379c1fa6918d499e6fbc832533938eb4fc35eb4a35c8f9da2f2c3fef00eadc",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case02.json",
    "Sha256": "d453f6fff795ed579a611cb5eb6918422743183d3f27f6f0b9e7d76f5b7032b8",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case03.SLDPRT",
    "Sha256": "0b7d019a93b6ec49da8dab607812a7b1da352eec9e33df841e9f0d234b9f789d",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case03.json",
    "Sha256": "9c084395e5a481820ee8dde8ba8ccfb887b20efbc77220a7ddd780bc36d81fae",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case04.SLDPRT",
    "Sha256": "458891cff51315da08f718348e33a013b4a69dba791dc8fb36657c9e2380acde",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case04.json",
    "Sha256": "b003fefa40983161260c0a7942a3ff20fc2836494c918103ee9dcd9067d351c7",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case05.SLDPRT",
    "Sha256": "e1e291f19325f85dcf31b883b549e6efa51eeab95af3113293ba7ef89f71c7cb",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case05.json",
    "Sha256": "b003fefa40983161260c0a7942a3ff20fc2836494c918103ee9dcd9067d351c7",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case06.SLDPRT",
    "Sha256": "244f3efdd1ebf6dba21646644a0495833ab51eb82c54ffa45b41f9be4e605893",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case06.json",
    "Sha256": "ba115faf62aa01f5d3e806f1fa63ef15724c4fa81ca5e50050860248984edb82",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case07.SLDPRT",
    "Sha256": "7c7bfc741a4e3ebe57503a42fa1b63b351e65b2e48f1f07e3e77e4344463e803",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Cases/Case07.json",
    "Sha256": "4953e68f76bb36b039affe76bdbbfd61f62750eba6b3ac96b96a4b981e8380fe",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Manifest.json",
    "Sha256": "d84c70515868bc6cd267e3be087cf376fbd0f0ec408853168c6381069d49f119",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/README.md",
    "Sha256": "62a4a0d36a0ff767f5f809871d08549bd8cc24ad1873b79e5593cbe8e3767660",
    "IdenticalSourcePrs": [532, 534]
  },
  {
    "Path": "re/solidworks/SavedEdit20261207/Verify.py",
    "Sha256": "b5ff76fbc2a2df67c321506d24009e43f48bdc7aeae65d9f6d607cff1c20c25f",
    "IdenticalSourcePrs": [532, 534]
  }
]
```

## Preserved planning records

These complete records preserve ownership, dependencies, limits and evidence moved out of the bounded planning input. The planning summaries link here; original source records and native acceptance obligations remain active.

```json
[
  {
    "Id": "ReaderWriterSwarmDelivery",
    "Name": "Coordinate complete reader and writer implementation",
    "Status": "active",
    "Owner": "Codex original session",
    "Agent": "Codex session 01a2312a-51f2-7e61-8a76-99cd097a511f",
    "Runner": "OpenAI",
    "Parent": "B08",
    "Dependencies": [],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/swarm-shared-semantic-20261201",
    "Exit": "Every assigned increment has source-owner and generative implementation, revision-bound process and native acceptance, current PR approval and applicable CI; full parent CAD requirements remain explicit",
    "Blocker": "Full source semantics, selected annular regions and saved-body ownership, broader generative writing, material alias/texture roles and independent held-out/native/public cross-format qualification remain unfinished",
    "CoordinationBranch": "codex/swarm-reader-writer-registers",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/437",
    "PublicationPolicy": "Three consolidated package PRs; larger coherent follow-up commits; push authorized; no merge/queue/auto-merge authorization; further automated review requests only when necessary under the user's later instruction",
    "Verification": {
      "Details": "re/automation/Acceptance/CatalogueBuilderIntegration/PreservedPlanningClaim.json",
      "Qualification": "Historical process evidence only; full acceptance remains unfinished"
    },
    "SupersededDeliveries": [
      {
        "PullRequest": 438,
        "FilesRetained": 22,
        "PreservedIn": "0db73db48d731b26942a97ce2b1beb3c84841e8a"
      },
      {
        "PullRequest": 439,
        "FilesRetained": 5,
        "PreservedIn": "0db73db48d731b26942a97ce2b1beb3c84841e8a"
      }
    ],
    "ResourceOwners": {
      "CadApplications": "01a23134-cf29-7a63-bfee-a7a928a39683",
      "SolidworksReaHopper": "01a23134-a141-7d00-973c-1d0a0494edf5 (static analysis only)",
      "ReaHopperRelease": "Confirmed no prior sessions, documents or leases on2026-12-01",
      "FusionBinaryAnalysis": "prohibited",
      "DynamicDebuggerAndCad": "01a23134-cf29-7a63-bfee-a7a928a39683"
    },
    "StorageRecovery": {
      "Repository": "independent D: Git object and linked-worktree metadata storage",
      "OriginalRepositoryAndWorktrees": "preserved",
      "Source": "re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityMeasured.json"
    },
    "History": "re/automation/Acceptance/CatalogueBuilderIntegration/PreservedPlanningClaim.json"
  },
  {
    "Id": "SwarmSolidworksClosure",
    "Name": "Implement SOLIDWORKS reader and writer semantic closure",
    "Status": "active",
    "Owner": "Codex SOLIDWORKS worker",
    "Agent": "Codex session 01a23132-f692-7e31-8f06-65199d49523b gpt-6.2-sol medium",
    "Runner": "OpenAI",
    "Parent": "ReaderWriterSwarmDelivery",
    "Dependencies": ["A04", "A12"],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/swarm-sw-semantic-closure",
    "Exit": "Selected saved-part semantic and generative-writer increments preserve source ownership and pass SDK, held-out and measured editable-native acceptance",
    "Blocker": "Selected annular feature-region/hole ownership, saved-body producer/partition ownership, populated configuration/property writing and generated-annular native qualification remain unfinished; exact loop, radius, centre and first-body subset checks pass",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/440",
    "ObservedHead": "0e40fbef3e1e845f5fcda95065ddb6821c453699",
    "Verification": "Owner reports 43 SDK/CLI integration cases and CI Agg at 81669d72aaf919e3950f9ab47a0a5bda9162117f; direct pinned P03 source/candidate graphs match 57 nodes with 0 reference differences, while raw native fields remain unresolved. Exact 29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a passed width/height native edits and fresh reopens in 10 processes with saved-state SDK c0a401a607759fb0c2589647c2a22af65ebb7ce1. Coordinator matched24 native receipt and14 archive digests across independent annular controls; no Kit writer evaluated. Newer header/annular/loader changes retain their own required verification. Coordinator independently verified16 full/design/JSON/CLI reads of four pinned annular archives and12 targeted annular/P03/P04/material SDK/CLI cases on tree eed4b33856c3fa3e05d5aaf6afff57046eae7e63; saved Merge request is preserved separately from first-body Create effect",
    "CompatibilityLimit": "Expanded root record pins f5b5bc1656df639d9d4f6fd1553f0aa50c73a287; later summary-provenance and collector changes require applicable fresh checks; no native receipt transfers to a changed archive. Later intake verification pins 81669d72aaf919e3950f9ab47a0a5bda9162117f on tree499195b6cf7e64c0aa196eab1b91ded000cdf150 with all205 selected cases verified across attempts; later changes remain unverified by this record",
    "QueueIntegration": {
      "Agent": "T3 Code Codex /root, gpt-6.1-sol high",
      "Branch": "fix/pr440-queue-20261201",
      "Status": "in progress",
      "Blocker": "Fresh current-head CI and review and native merge-group acceptance; native project synchronization unavailable; existing native qualification limits remain unchanged",
      "Verification": "38 real SDK CLI source-custody saved-part and archive comparison/construction process cases passed in 50.09 seconds; static checks and planning freshness pass; source digests retained in FirstBodyResearchCompatibility.json",
      "History": "re/automation/Acceptance/ResidentReader20261203/PlanningHistory.json",
      "Boundary": "Every unchanged historical revision, repair and qualification limit is retained in History"
    }
  },
  {
    "Id": "SwarmSharedClosure",
    "Name": "Implement shared conversion and independent native verification",
    "Status": "active",
    "Owner": "Codex shared worker",
    "Agent": "Codex session 01a23133-3809-7da0-97f0-943cd6292b52 gpt-6.2-sol medium",
    "Runner": "OpenAI",
    "Parent": "ReaderWriterSwarmDelivery",
    "Dependencies": ["A03", "A06", "A08", "A13"],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/swarm-shared-semantic-20261201",
    "Exit": "Shared correspondence and SDK/CLI publication pass real-process checks; each claimed native result binds exact candidates and healthy control/edit/restore/rebuild/save/reopen evidence",
    "Blocker": "Complete shared/source qualification, alias/texture material-role proof, remaining native held-outs, current-revision CI and necessary configured review remain unfinished; regular-file input aliases now refuse before source reads or writes",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/437",
    "ObservedHead": "bbf6043131aaa77f277cee9dca6e30906ca06e10",
    "Verification": {
      "Source": "re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityLinkedReaders.json",
      "EarlierSources": [
        "re/automation/Acceptance/ReaderWriterSwarm20261201/Compatibility.json",
        "re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityRefresh.json",
        "re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityExpansion.json",
        "re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityIntake.json",
        "re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityPublication.json",
        "re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityMeasured.json"
      ],
      "MaterialProof": "re/automation/Acceptance/ReaderWriterSwarm20261201/FusionMaterialBijection.json",
      "SourceFreeNative": "re/Fusion/LocalOracle/CircularSpanLifecycle/DirectOwnedNativeContrastLifecycle.json",
      "SourceFreeEvidenceRevision": "41a1285f65a99394e9c773ab386df12a39c53954",
      "SourceFreeCandidateSha256": "bb8d0da3371d877c3e44ec241a0e7038fffeaf23b3bcd6f80956ad76f7b5e732",
      "NativeScope": "One source-free candidate completed 8 distinct native processes and 4 strict saved reads; exact restored graph equality remains false, with explicit scoped material correspondence and whole publication qualification false",
      "PriorCuboid": "re/Fusion/LocalOracle/EncoderRoundTrip/MaterialMatchedBaseline/RunRecord.json",
      "AliasRepair": "38 selected API/registry process cases passed at6b41; four independent path/handle/hard-link counterexamples now refuse before input reads or mutation",
      "BlueNative": "Root verified8 receipt sets,6 archive digests and8 ordered native lifetimes with22 geometry/16 candidate material replays; four saved material checks retain both unresolved groups; complete restored graph has two linked material-id differences; no publication receipt"
    }
  },
  {
    "Id": "CadCampaignReferenceBuilders",
    "Name": "Sixteen selected SOLIDWORKS reference and plane capture builders",
    "Branch": "feat/cad-capture-controller-20261204",
    "Thread": "thread:delegated-task:command%3Amcp%3A48d52099-f237-40ab-ac7c-43ec29f1c445%3Adelegate-task%3A271b3642-73e4-401c-804f-e70125ea3cc0",
    "Scope": "16 reference and plane scopes from343 candidate matrix; existing parent owners retained",
    "OwnRegister": "re/CadCampaignReferenceBuilders",
    "Status": "active",
    "Owner": "jdharcourt",
    "Agent": "T3 Code Codex /root session 99a4b6cf-ab9e-4ddf-9089-786469f1ea0c gpt-6.1-sol high",
    "Runner": "OpenAI",
    "Source": "re/CadCampaign20261204/Task.json",
    "Area": "SOLIDWORKS",
    "Dependencies": ["A14"],
    "ExternalResource": "None for offline implementation; root exclusively owns native CAD dispatch",
    "Exit": "Working native builders and independent expectation/readback verifiers with process checks and root-executed native capture/decode evidence; all unverified states remain explicit",
    "ImplementationAgent": "T3 Code Codex thread:delegated-task:command%3Amcp%3A48d52099-f237-40ab-ac7c-43ec29f1c445%3Adelegate-task%3A271b3642-73e4-401c-804f-e70125ea3cc0 gpt-6.1-sol high",
    "NativeQualificationOwner": "jdharcourt",
    "ImplementationStatus": "bounded offline builder/verifier implementation complete; child exit remains unfinished",
    "Handoff": "Offline implementation handed to root for native measurement, decoder qualification and delivery; previous implementation agent retained separately",
    "Blocker": "10native cases/30archives verified at0153; csys3basisrefusals and centre-of-mass interface failure preserved. Later a56 and old0153 controlled launches forcedownedcleanup; native stopped, offline semantic model work continues",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/477"
  },
  {
    "Id": "A08-NativePendingContention",
    "Name": "Retain pending native work during sqlite contention",
    "Status": "checking",
    "Owner": "Stephen316",
    "Agent": "Codex /root/fix_sqlite_lock",
    "Runner": "OpenAI",
    "Area": "Infrastructure",
    "Dependencies": [],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/supervisor-native-pending-lock",
    "ExternalResource": "No native oracle; original failed run store and captures remain untouched",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/507",
    "Exit": "Independent sqlite contention and release process check passes; non-contention errors preserved; current-head PR CI and configured review pass; queue acceptance remains separate",
    "Verification": "NativePending contention process fixture passed on Windows Python 3.14; CheckNativeBusy 1 passed in 1.69 seconds; source code fe48cc997ada836625445bfef636e36b0a938d14",
    "Blocker": "Current-head remote CI pending; planning outputs refreshed; live project synchronization coordinated by parent task"
  },
  {
    "Id": "PR472ConflictRepair",
    "Name": "Integrate selected extrusion dimension with current main",
    "Status": "active",
    "Owner": "jdharcourt",
    "Agent": "T3 Code Codex /root fix/pr472-merge-conflicts-20261205",
    "Runner": "OpenAI",
    "Area": "SOLIDWORKS",
    "Dependencies": ["A04"],
    "Source": "Documentation/Changes/Solidworks/Inspection/Model/SolidworksPrimaryExtrusionDimension.md",
    "Branch": "codex/native-depth-mismatch",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/472",
    "Exit": "Current main integration preserves both reader scopes with rebuilt planning, current-head CI and configured review; native acceptance remains separate",
    "Blocker": "Current-head verification pending; original scope ownership retained; native project synchronization unavailable without read:project"
  },
  {
    "Id": "A10-CatalogueGapReplay",
    "Name": "Group SOLIDWORKS reader gaps for Codex and offline replay",
    "Status": "active",
    "Owner": "Codex",
    "Agent": "Codex",
    "Runner": "Local Codex",
    "Parent": "A10",
    "Dependencies": ["A10", "A08-FinalProgrammeCandidate"],
    "Source": "Documentation/Reference/Research/AutomationSteps.md#a10-cataloguegapreplay",
    "Branch": "feat/solidworks-codex-gap-replay",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/522",
    "Exit": "Show one bounded request per grouped decoder gap, replay the candidate on retained files before further native work, preserve replay outcomes across resume, and pass current revision CI and review",
    "Blocker": "Current delivery CI and configured review remain pending. The pinned qualification image is unavailable on the local host."
  },
  {
    "Id": "A04-MidplaneTermination",
    "Name": "Preserve midplane reader intent",
    "Status": "checking",
    "Owner": "Codex",
    "Area": "SOLIDWORKS",
    "Dependencies": ["A04"],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Exit": "Source comparisons, SDK replay, CI and review",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/469"
  },
  {
    "Id": "A08-ProgrammeRecoveryComposition",
    "Name": "Integrate checkpoint-safe programme recovery",
    "Status": "active",
    "Owner": "Stephen316",
    "Agent": "Codex failure-cache integration worker",
    "Runner": "OpenAI",
    "Parent": "A08",
    "Dependencies": ["A03"],
    "Source": "Documentation/Changes/Research/Supervisor/Catalogue/Recovery/CatalogueProgrammeRecoveryComposition.md",
    "Branch": "codex/programme-cache-delivery",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/493",
    "Exit": "Exact scoped source composition, strict controller/corpus process proof, unchanged qualification flags, current-head CI and configured approval",
    "Blocker": "Bounded runtime and shared-suite corpus proof passed; current-head CI and configured approval pending; fresh native acceptance remains separate"
  },
  {
    "Id": "A08-FinalProgrammeCandidate",
    "Name": "Compose final explicitly rooted programme runtime",
    "Status": "active",
    "Owner": "Stephen316",
    "Agent": "Codex /root/resume_cache",
    "Runner": "OpenAI",
    "Parent": "A08",
    "Dependencies": ["A03", "A08-ProgrammeRecoveryComposition"],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/programme-final-runtime",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/496",
    "Exit": "Exact clean committed runtime, installed explicit-root CLI, planning/holdout safety, strict source refusal, immutable retained-fillet replay, current-head CI and actual configured approval; future native work separately owned",
    "Blocker": "Current-head CI/configured approval remain required; native/portable semantics and merge-group acceptance remain open",
    "Verification": "12 planning checks; installed CLI28.3657s; strict old-source refusal; controller178.1993s preserves5archives/290issues and original hashes/nondecode counts, no native jobs",
    "Evidence": "re/acceptance/FinalProgrammeCandidate20261205/ProcessProof.json"
  },
  {
    "Id": "A08-CATALOGUE-FAILURE-CACHE",
    "Name": "Cache unresolved catalogue stages and batch sealed decode replay",
    "Status": "active",
    "Owner": "Stephen316",
    "Agent": "Codex failure-cache agent",
    "Runner": "OpenAI",
    "Parent": "A08",
    "Dependencies": ["A03"],
    "Source": "Documentation/Changes/Research/Supervisor/Catalogue/Recovery/CatalogueFailureCache.md",
    "Branch": "codex/batched-failure-recovery",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/482",
    "Exit": "Canonical retained-capture/controller process cache invalidation and refusal; current CI and configured approval",
    "Blocker": "Bounded schema2 process evidence complete; current-head CI and configured approval pending; general native failure taxonomy and model repair remain open"
  },
  {
    "Id": "A08-DecoderRootCauses",
    "Name": "Repair fabricated chamfer termination metadata",
    "Status": "active",
    "Owner": "Stephen316",
    "Agent": "Codex /root/resume_cache",
    "Runner": "OpenAI",
    "Parent": "A08",
    "Dependencies": ["A08-FinalProgrammeCandidate"],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/catalogue-decoder-root-causes",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/497",
    "Exit": "Authenticated SDK archive controls, genuine unknown preservation, shared-suite process coverage and current-head CI/configured approval",
    "Blocker": "Publication gates pending; all broader semantics and portable acceptance remain unresolved",
    "Verification": "38 real archives:16 metadata repairs/22 identical controls; shared suite1passed63.57s; three original stores unchanged; no native jobs",
    "Evidence": "re/acceptance/CatalogueDecoderRootCauses/SharedSuiteProof.json"
  },
  {
    "Id": "A08-SimpleHoleDecoder",
    "Name": "Investigate preserved simple-hole decoder findings",
    "Status": "active",
    "Owner": "Stephen316",
    "Agent": "Codex /root/resume_cache",
    "Runner": "OpenAI",
    "Parent": "A08",
    "Dependencies": ["A08-DecoderRootCauses"],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/simple-hole-decoder",
    "DeliveryPR": "https://github.com/TryUniCAD/Kit/pull/505",
    "Exit": "Grouped source-bound diagnostic, original hashes and unresolved status preserved, current-head CI/configured approval; production fixes require structural proof",
    "Blocker": "Native scalar ownership and termination grammar unproven; REA analysis engines/client registration unavailable",
    "Verification": "20 public SDK double reads unchanged in27.897s;1266unresolved findings retained,0native jobs",
    "Evidence": "re/acceptance/SimpleHoleDecoder/ProcessProof.json"
  },
  {
    "Id": "A08c-MoveBodyDecode",
    "Name": "Recover exact rounded metric move coordinate binding",
    "Status": "checking",
    "Owner": "Stephen316",
    "Agent": "Codex /root/fix_sqlite_lock",
    "Runner": "OpenAI",
    "Area": "SOLIDWORKS",
    "Dependencies": [],
    "Source": "Documentation/Reference/Research/AutomationSteps.md",
    "Branch": "codex/catalogue-move-metric-delivery",
    "DeliveryPR": "",
    "ExternalResource": "No native oracle; original qualified archives and store remain immutable",
    "Exit": "Exact scoped coordinate and provenance recovered; other15neutral documents unchanged; ambiguous and mismatched stream bindings refused; remote gates remain separate",
    "Verification": "Measured original source and process proof remain revision bound; no new native run or portable acceptance is claimed by this delivery branch",
    "Blocker": "Separate narrow delivery source verification, explicit publication approval if enforced, current-head CI and configured review remain pending; merge-group acceptance is separate"
  }
]
```

## Verification status

Initial combined run: 61 passed, 12 capability skips, 19 failures and 5 collection errors. Required checkout setup, collection repairs and clean-source verification were subsequently applied. Follow-up run: 69 passed, 12 capability skips and 14 failures; a separate matching research checkout and historical commit were then provisioned. Neither failed attempt establishes acceptance. Final process and policy results are recorded in the change entry.

Live project sync was attempted and refused for insufficient project scope. Automatic approval review rejected requesting a broader token as outside authorized scope; no remote project update succeeded.

## Published supersession readback

Replacement: [PR #536](https://github.com/TryUniCAD/Kit/pull/536). Each original was closed only after the pinned head matched fresh GitHub metadata and the published replacement retained it. Source branches remain intact. This is supersession into a pending delivery, not 26 original merges into main.

```json
{
  "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f",
  "closed": [
    {
      "number": 469,
      "head": "d43502f6970529b786d89791b4acaa0f527af798",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 471,
      "head": "e933fc09abe21ef15384cecf3c44ac7003569311",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 472,
      "head": "4d4e495c64fbbf33081bc25cbc68e4814d45547a",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 473,
      "head": "86b3ed1a2aef513c70585378c0cf3fea8cbd3e49",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 481,
      "head": "6caccb0a22556ccfed0c48337b72e4a420288e36",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 482,
      "head": "1eab2f81096dabfb57b2cd505fc85ca08a9b7795",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 484,
      "head": "64120e39ca29ad062d8fc189ee8dde0153ec7651",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 485,
      "head": "ad4208f406969fbdfbcb47a5a76772c0f73a9f94",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 486,
      "head": "a9888cd197b80ed9e66aa9a753efcfb3272a9cca",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 497,
      "head": "fef053f7d7ff3f09fb457c9d734ae4b937fe6042",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 499,
      "head": "9d6b4da900b28f7aad90d79024fdbac05b885311",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 500,
      "head": "3628906b6abbf599d50a1b120ea89660a3f9ff69",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 504,
      "head": "5a06d57a1cecb0c8261e3bb448b527a232b333d3",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 505,
      "head": "01acbe0e049d920ee772630088c31a6297317a3a",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 507,
      "head": "3b47a663607fa529fae051490aa1f7329f4c931a",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 511,
      "head": "c622e43c300007e378ff980758ba1fd1598e12e2",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 518,
      "head": "99b6ceab704050590b8754207d85307c05732a6d",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 522,
      "head": "16f18fb452d7e37f0aa219bbe7aac99de85d26f1",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 523,
      "head": "655d04093e72710091c0d1a34d46e2d41934bee8",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 524,
      "head": "1b45383eb289d04798e5a1c5440ea29244e59024",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 526,
      "head": "d2f9e04eecd66b01f557d7d4192c288759db57fc",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 527,
      "head": "95b8841d2b36a9759bbcd7bdb8fe40fa5c70b0af",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 532,
      "head": "1f0af340429af727f9e3ef18b197140644ed2c91",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 533,
      "head": "3596f0e12090994844727b595f4eceff41346f71",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 534,
      "head": "e2e75042e0159636822726ecd6dca6b62aa2a7de",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    },
    {
      "number": 535,
      "head": "008baec24fa6c418eb12c71f690e871ccb839089",
      "replacement": 536,
      "incorporatedAt": "1c3425da856f708a7633cb43d25f29dd909ab11f"
    }
  ],
  "readback": [
    {
      "number": 535,
      "title": "fix(research): retry confirmed owned heap exits after COM worker failure",
      "url": "https://github.com/TryUniCAD/Kit/pull/535",
      "author": "Stephen316",
      "headBranch": "codex/native-crash-retry",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:15:34Z"
    },
    {
      "number": 534,
      "title": "fix(solidworks): preserve typed intent after independent saved edits",
      "url": "https://github.com/TryUniCAD/Kit/pull/534",
      "author": "Stephen316",
      "headBranch": "codex/saved-edit-typed-intent",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:15:29Z"
    },
    {
      "number": 533,
      "title": "feat(research): retain continuous reader writer batches",
      "url": "https://github.com/TryUniCAD/Kit/pull/533",
      "author": "Stephen316",
      "headBranch": "codex/continuous-reader-writer",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:15:24Z"
    },
    {
      "number": 532,
      "title": "feat(research): qualify corrections after reader writer failures",
      "url": "https://github.com/TryUniCAD/Kit/pull/532",
      "author": "Stephen316",
      "headBranch": "codex/reader-writer-correction",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "changes-requested",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:15:19Z"
    },
    {
      "number": 527,
      "title": "perf: cache and batch saved SOLIDWORKS repair checks",
      "url": "https://github.com/TryUniCAD/Kit/pull/527",
      "author": "Stephen316",
      "headBranch": "codex/solidworks-replay-speed",
      "baseBranch": "codex/solidworks-failure-details",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:15:14Z"
    },
    {
      "number": 526,
      "title": "feat: show expected and actual saved SOLIDWORKS failures to Codex",
      "url": "https://github.com/TryUniCAD/Kit/pull/526",
      "author": "Stephen316",
      "headBranch": "codex/solidworks-failure-details",
      "baseBranch": "codex/solidworks-auto-repair",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:15:09Z"
    },
    {
      "number": 524,
      "title": "feat: run saved SOLIDWORKS repairs in the automated programme",
      "url": "https://github.com/TryUniCAD/Kit/pull/524",
      "author": "Stephen316",
      "headBranch": "codex/solidworks-auto-repair",
      "baseBranch": "feat/solidworks-codex-gap-replay",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:15:03Z"
    },
    {
      "number": 523,
      "title": "fix(research): prevent repeated SOLIDWORKS desktop trial failures",
      "url": "https://github.com/TryUniCAD/Kit/pull/523",
      "author": "Stephen316",
      "headBranch": "codex/trial-pipeline-redesign",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:58Z"
    },
    {
      "number": 522,
      "title": "feat(research): group unresolved rules for Codex and offline replay",
      "url": "https://github.com/TryUniCAD/Kit/pull/522",
      "author": "Stephen316",
      "headBranch": "feat/solidworks-codex-gap-replay",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:53Z"
    },
    {
      "number": 518,
      "title": "fix(solidworks): read saved point-distance records and handles",
      "url": "https://github.com/TryUniCAD/Kit/pull/518",
      "author": "Stephen316",
      "headBranch": "codex/catalogue-sketch-g2-decoder",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:48Z"
    },
    {
      "number": 511,
      "title": "fix(solidworks): preserve exact metric move coordinates",
      "url": "https://github.com/TryUniCAD/Kit/pull/511",
      "author": "Stephen316",
      "headBranch": "codex/catalogue-move-metric-delivery",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:41Z"
    },
    {
      "number": 507,
      "title": "fix(research): retain pending work during sqlite contention",
      "url": "https://github.com/TryUniCAD/Kit/pull/507",
      "author": "Stephen316",
      "headBranch": "codex/supervisor-native-pending-lock",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:14:33Z"
    },
    {
      "number": 505,
      "title": "research(solidworks): preserve grouped simple-hole decoder findings",
      "url": "https://github.com/TryUniCAD/Kit/pull/505",
      "author": "Stephen316",
      "headBranch": "codex/simple-hole-decoder",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:28Z"
    },
    {
      "number": 504,
      "title": "docs: record matched solidworks desktop timing",
      "url": "https://github.com/TryUniCAD/Kit/pull/504",
      "author": "Stephen316",
      "headBranch": "codex/fair-trial-comparison",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:23Z"
    },
    {
      "number": 500,
      "title": "docs(research): prepare bounded chamfer semantic controls",
      "url": "https://github.com/TryUniCAD/Kit/pull/500",
      "author": "Stephen316",
      "headBranch": "codex/chamfer-semantic-controls",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:17Z"
    },
    {
      "number": 499,
      "title": "feat(research): retain measured chamfer qualification composition",
      "url": "https://github.com/TryUniCAD/Kit/pull/499",
      "author": "Stephen316",
      "headBranch": "codex/programme-chamfer-qualification",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:12Z"
    },
    {
      "number": 497,
      "title": "fix(solidworks): omit fabricated chamfer termination metadata",
      "url": "https://github.com/TryUniCAD/Kit/pull/497",
      "author": "Stephen316",
      "headBranch": "codex/catalogue-decoder-root-causes",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:07Z"
    },
    {
      "number": 486,
      "title": "fix(cli): route desktop trials before catalogue preset defaults",
      "url": "https://github.com/TryUniCAD/Kit/pull/486",
      "author": "Stephen316",
      "headBranch": "codex/trial-desktop-handoff",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:14:02Z"
    },
    {
      "number": 485,
      "title": "perf(research): reuse native edge measurements and pinned writer decodes",
      "url": "https://github.com/TryUniCAD/Kit/pull/485",
      "author": "Stephen316",
      "headBranch": "codex/trial-measurement-reuse",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:13:56Z"
    },
    {
      "number": 484,
      "title": "feat(research): replay retained SOLIDWORKS catalogue archives offline",
      "url": "https://github.com/TryUniCAD/Kit/pull/484",
      "author": "Stephen316",
      "headBranch": "codex/catalogue-offline-replay",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:13:52Z"
    },
    {
      "number": 482,
      "title": "Cache unresolved catalogue stages and batch sealed reader replay",
      "url": "https://github.com/TryUniCAD/Kit/pull/482",
      "author": "Stephen316",
      "headBranch": "codex/batched-failure-recovery",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:13:47Z"
    },
    {
      "number": 481,
      "title": "Group fresh SOLIDWORKS reopens by desktop trial",
      "url": "https://github.com/TryUniCAD/Kit/pull/481",
      "author": "Stephen316",
      "headBranch": "codex/trial-first-reopens",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:13:41Z"
    },
    {
      "number": 473,
      "title": "fix(research): enable native defaults for modern solidworks programmes",
      "url": "https://github.com/TryUniCAD/Kit/pull/473",
      "author": "Stephen316",
      "headBranch": "codex/explicit-root-run-defaults",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "review-required",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:13:36Z"
    },
    {
      "number": 472,
      "title": "fix(solidworks): consume selected primary extrusion dimension",
      "url": "https://github.com/TryUniCAD/Kit/pull/472",
      "author": "Stephen316",
      "headBranch": "codex/native-depth-mismatch",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:13:31Z"
    },
    {
      "number": 471,
      "title": "fix(research): bind catalogue native source evidence",
      "url": "https://github.com/TryUniCAD/Kit/pull/471",
      "author": "Stephen316",
      "headBranch": "codex/native-capture-evidence-binding",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "passing",
      "updatedAt": "2026-12-07T11:13:26Z"
    },
    {
      "number": 469,
      "title": "fix(solidworks): preserve midplane extrusion intent",
      "url": "https://github.com/TryUniCAD/Kit/pull/469",
      "author": "Stephen316",
      "headBranch": "codex/solidworks-catalogue-gap-repair",
      "baseBranch": "main",
      "state": "closed",
      "isDraft": false,
      "reviewDecision": "approved",
      "checksState": "failing",
      "updatedAt": "2026-12-07T11:13:18Z"
    }
  ]
}
```

## Final process and policy evidence

- Combined clean candidate `a1844563571a27c18f20f100c713a1c32c526967`: 81 passed, 12 capability skips, two failures. macOS output-path alias repaired at `1c3425da856f708a7633cb43d25f29dd909ab11f`; saved-file repair plus planning-budget selection: six passed. The one remaining inference admission failure retains its actual supervisor observation: 3,769,401,344 available bytes versus unchanged 4,294,967,296 reserve bytes.
- Final saved-schema factoring preserves all 32 registry entries exactly. Affected public-reader/capture selection: 10 passed. No CAD or model process was launched.
- Black 26.10.1, Prettier 3.10.2, Pyright 1.1.414 and scoped steering used the repository baseline. Pyright has zero errors/warnings and reports three existing unrecognized configuration keys.
- Full-range whitespace inspection identifies original CRLF evidence and unified-patch blank context markers. These are retained byte-identical; they are not rewritten to manufacture a whitespace-clean historical artifact. Authored source and documentation are checked separately. No CI rule is changed.
- Hosted checks do not yet establish applicable PR CI or actual configured approval. Actions-permission readback returns HTTP 403; previous source reports say Actions is disabled, but this task does not independently verify the current setting or change it.

Local receipt hashes:

| Receipt                   | SHA-256                                                            |
| ------------------------- | ------------------------------------------------------------------ |
| ResearchPytest.xml        | `9fa76106c18c799739b9c2e0dd41f5668d046c523c8512e55e4258b1aa4f4145` |
| ResearchPytestRetry.xml   | `be2477db841668235bd65d9aead7152b3fc92ae0d2302a426ac8116aecb6119d` |
| ResearchCombined.xml      | `f729c3407df2a2a30c9d69f65103f69370be7167676a40366ae28fcdcf3626b7` |
| ResearchFocused.xml       | `66e3658e33a7a86e84e0cae6b6a0378ea865d3a15e70de156be417a0b89cba3f` |
| ResearchSdkFinal.xml      | `ad4b7cb132e7128adb55fc82de148d1fc733ee124a2a583dcbbd064b2a75e57d` |
| ResearchPinnedPyright.log | `e50177d01143872a3e924d5460638c2433cce88e4595c7bc4bd0a0e4d92f99f0` |
