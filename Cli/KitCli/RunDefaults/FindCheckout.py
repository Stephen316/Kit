# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from pathlib import Path as FilePath
from os import environ as KEnvironment


# research shortcuts must select a complete local checkout before they execute any workflow
def FindCheckout() -> FilePath:
    Configured = KEnvironment.get("KIT_RESEARCH_CHECKOUT")
    Candidates: tuple[FilePath, ...] = (
        (FilePath(Configured).expanduser(),)
        if Configured
        else (
            FilePath.cwd(),
            *FilePath.cwd().parents,
            FilePath(__file__).resolve().parents[3],
        )
    )
    for Candidate in Candidates:
        if (
            (Candidate / ".git").exists()
            and (Candidate / "src/convert").is_dir()
            and (
                Candidate / "re/automation/InferenceGrid/RunFeatureCatalogue.py"
            ).is_file()
        ):
            return Candidate
    raise ValueError(
        "Run from a trusted Kit checkout or configure ~/.kit/RunDefaults.json"
    )
