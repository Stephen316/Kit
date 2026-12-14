# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256 as HashBytes
from json import dumps as EncodeJson
from os import getpid as GetPid
from pathlib import Path as FilePath
from sys import argv as Arguments, stderr as ErrorOutput


# native files are represented by disposable payloads for process recovery checks
def WritePhase(
    CasePath: FilePath, Recipe: str, PhaseName: str, Outcome: str, Marker: str
) -> dict[str, str]:
    RecipePath = CasePath / Recipe
    Baseline = RecipePath / f"{Recipe}-solidworks-baseline-a.SLDPRT"
    if PhaseName == "first":
        RecipePath.mkdir()
        _ = Baseline.write_text(Marker, encoding="ascii")
        ConfigHash = HashBytes(
            (CasePath / "ConfiguredCase.json").read_bytes()
        ).hexdigest()
        _ = (RecipePath / "first.json").write_text(
            EncodeJson({"configuration_sha256": ConfigHash}),
            encoding="ascii",
        )
    else:
        for NameValue in (
            f"{Recipe}-solidworks-baseline-b.SLDPRT",
            f"{Recipe}-solidworks-edit-depth-2.SLDPRT",
            f"{Recipe}-solidworks-units-inch.SLDPRT",
            "measurements.json",
            "receipt.json",
        ):
            with (RecipePath / NameValue).open("x", encoding="ascii") as Output:
                _ = Output.write(Marker)
        if Outcome == "changed":
            _ = Baseline.write_text("damaged source", encoding="ascii")
    with (CasePath / f"{PhaseName}-timings.json").open("x", encoding="ascii") as Timing:
        _ = Timing.write(Marker)
    return {
        "path": str(Baseline),
        "sha256": HashBytes(Baseline.read_bytes()).hexdigest(),
    }


# a fresh operating system process must leave the partial files behind when it fails
def RunPhase() -> int:
    Marker, PhaseInput, Outcome = Arguments[1:]
    PhaseName = {"first": "first", "second": "second"}[PhaseInput]
    if Outcome in {
        "registration",
        "legacy_registration",
        "attachment_exit",
        "identity",
        "validation",
        "attached_timeout",
        "unconfirmed_registration",
        "registration_exhausted",
    }:
        Message = {
            "legacy_registration": "Owned SOLIDWORKS automation unavailable global_rot=0 owned_rot=587 rejected_calls=0 process_exited=False",
            "attachment_exit": "The held SOLIDWORKS process identity changed during passive attachment",
            "identity": "The held SOLIDWORKS process identity changed during passive attachment",
            "validation": "Configured authoring input hash changed",
        }.get(
            Outcome,
            "Owned SOLIDWORKS automation \r\r\nunavailable owned_rot=581 rejected_calls=0 process_exited=False",
        )
        print(Message, file=ErrorOutput)
        return 1
    CasePath = FilePath.cwd()
    Roster = [WritePhase(CasePath, CasePath.name, PhaseName, Outcome, Marker)]
    print(EncodeJson({"pid": GetPid(), "retained_documents": Roster}))
    return int(Outcome != "success")


if __name__ == "__main__":
    raise SystemExit(RunPhase())
