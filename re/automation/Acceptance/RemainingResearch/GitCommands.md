<!--
SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin

This SPDX license identifier and copyright notice must not be
removed, altered, or obscured. Doing so is a material breach of
the PolyForm Strict License 1.0.0 and voids all licenses granted
to you under it immediately and permanently.
-->

# Research consolidation Git commands

These exact staging and commit commands were run in `/private/tmp/kit-research-consolidation` on `codex/remaining-research-consolidation`. Each pathspec file enumerates only task paths; original branches and the user workspace were preserved.

```sh
git add --pathspec-from-file=/private/tmp/ResearchStagePaths --pathspec-file-nul
git commit -m 'Feat - Integrate remaining catalogue repair stack'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths469 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 469'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths471 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 471'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths472 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 472'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths473 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 473'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths481 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 481'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths482 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 482'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths484 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 484'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths485 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 485'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths486 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 486'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths497 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 497'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths499 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 499'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths500 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 500'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths504 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 504'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths505 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 505'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths507 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 507'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths511 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 511'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths518 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 518'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths523 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 523'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths532 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 532'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths533 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 533'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths534 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 534'
git add --pathspec-from-file=/private/tmp/ResearchStagePaths535 --pathspec-file-nul
git commit -m 'Feat - Consolidate research PR 535'
git add src/convert/adapters/solidworks/Core/Native.py src/convert/adapters/solidworks/Core/LengthAttrs.py tests/CliResearch/CatalogueReplay/RepairTests.py tests/Research/SavedEdit/ProcessTests.py tests/Research/SavedEdit/SavedEditTests.py tests/Research/EncoderCorrection/ProcessTests.py tests/Research/EncoderCorrection/EncoderCorrectionTests.py tests/Convert/Solidworks/Core/ExtrusionPrimary/ExtrusionPrimaryTests.py
git commit -m 'Fix - Reconcile combined reader and process coverage'
git add --pathspec-from-file=/private/tmp/ResearchStageVerification --pathspec-file-nul
git commit -m 'Fix - Verify combined research delivery and preserve provenance'
git add tests/CliResearch/CatalogueReplay/RepairPeer.py Documentation/Gotchas/Research/Testing/TemporaryPathAliases.md Documentation/Changes/Research/Integration/RemainingResearchUnion.md
git commit -m 'Fix - Resolve repair fixture temporary paths'
```

Final staging and commit:

```sh
git add --pathspec-from-file=/private/tmp/ResearchStageFinal --pathspec-file-nul
git commit -m "Fix - Finalize research consolidation and supersession audit"
```
