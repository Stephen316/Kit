<!--
SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

This SPDX license identifier and copyright notice must not be
removed, altered, or obscured. Doing so is a material breach of
the PolyForm Strict License 1.0.0 and voids all licenses granted
to you under it immediately and permanently.
-->

# Compare existing capture recipe compilations

`CompareRecipeCompilations.py` captures canonical JSON for every registered
written recipe and paired SOLIDWORKS case at its default parameters. A later
run compares those exact canonical bytes and rejects removed or changed cases.
Optional demonstrator input compiles one assembly and one drawing recipe and
requires the document kind in both the compiled case and program. It compiles
each case twice, compares the canonical bytes, and prints their SHA-256 digest.

Run `python3 re/automation/CaptureTools/Catalogue/Recipes/CompareRecipeCompilations.py --capture /tmp/parts.json`
before modifying the compiler, then use `--compare /tmp/parts.json` afterwards.
For demonstrators, add `--demonstrators <file>`; its JSON is an array of
`{"document_kind": "assembly", "case": {...}}` and
`{"document_kind": "drawing", "case": {...}}` records.

The base snapshot and subsequent comparison contained 22 identical default
part cases, with aggregate SHA-256
`4e71f5af8d7654034f9be2c383b69b160b0f0d59a610722cc81133e0ec11cd5b`.
Demonstrators are not yet available, so that path has not been exercised.
This comparison includes each written case's generated edits and variants; it
does not prove identical behavior for every non-default input, compile the
native C# harness, or validate CAD output.
