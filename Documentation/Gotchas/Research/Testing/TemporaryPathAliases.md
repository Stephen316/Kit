<!--
SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin

This SPDX license identifier and copyright notice must not be
removed, altered, or obscured. Doing so is a material breach of
the PolyForm Strict License 1.0.0 and voids all licenses granted
to you under it immediately and permanently.
-->

# Temporary path aliases in process fixtures

On macOS, a subprocess output path may use `/var/folders` while its working directory reports the same location under `/private/var/folders`. Comparing their raw strings rejects a valid, identical output path before the deterministic provider fixture writes its result.

Resolve the explicit output path before comparing it with the current-directory candidate path. Keep the same filename, exclusive creation and output checks. The saved-file repair CLI process check exercises this alias without making a model request. This correction was required when running the combined research delivery on macOS.
