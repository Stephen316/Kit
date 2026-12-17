<!--
SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

This SPDX license identifier and copyright notice must not be
removed, altered, or obscured. Doing so is a material breach of
the PolyForm Strict License 1.0.0 and voids all licenses granted
to you under it immediately and permanently.
-->

# Compile document recipe fixtures

The recipe compiler supports reviewed document descriptors with real, integer,
enum, boolean, text, and document parameters. Non-numeric values carry their
explicit type. Document values declare a recipe, case, role, and kind. The
compiler copies these references and document-edit references into the case
prerequisites. Batch preparation must resolve each reference to a saved file
and its SHA-256 digest.

The assembly fixture inserts two existing part cases and gives the second an
explicit offset. The drawing fixture uses one part, one sheet, and three views.
Their parameter edits include document references. They are research fixtures,
not catalogue routes. The [configured phases](../Workers/SolidWorks/Documents/ConfiguredDocumentCaptureDispatch.md)
consume both demonstrators. Invalid recipe input raises `recipe input refused:`.
Parts omit `document_kind` and retain their previous canonical representation.

To compare against a snapshot captured before compiler changes, run:

```sh
python3 re/automation/CaptureTools/Catalogue/Recipes/CompareRecipeCompilations.py --compare /tmp/parts.json --demonstrators re/automation/CaptureTools/Catalogue/Recipes/DocumentDemonstrators.json
```

The comparison observed 22 byte-identical default part cases, with aggregate
SHA-256 `4e71f5af8d7654034f9be2c383b69b160b0f0d59a610722cc81133e0ec11cd5b`.
It compiled each document fixture twice with identical bytes. The assembly
digest was `9b4bcf0896ab4401467b469268ff2e09425b4a71b8c63427a8da4391d3fc499f`.
The drawing digest was `7dad9a9a7e9e64d85f123639907f8affc8f513670052db435411a778b5d5028f`.
This evidence covers compilation only. It does not establish native authoring,
file creation, reopen, or CAD acceptance.
