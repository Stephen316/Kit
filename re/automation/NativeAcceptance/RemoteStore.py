# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import os
import re

from NativeAcceptance.Records import FileHash, LockEndpoint, ReadJson, WriteJson


# durable request identities and exclusive host locks preserve the original decoder recovery discipline
@contextmanager
def StoredRun(request):
    if re.fullmatch(r"[0-9a-f]{64}", request["run_id"]) is None:
        raise ValueError("native run identity must bind the client output directory")
    pin = hashlib.sha256(
        json.dumps(request, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    root = Path.home() / ".kit/verification/RemoteRuns"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink() or (os.name == "posix" and root.stat().st_mode & 0o077):
        raise ValueError("remote native run store must be owner private")
    with LockEndpoint(root / (request["application"] + ".lock")):
        directory = root / pin
        directory.mkdir(mode=0o700, exist_ok=True)
        if directory.is_symlink():
            raise ValueError("remote native run must not be a linked directory")
        state = directory / "State.json"
        recorded = False
        if state.exists():
            record = ReadJson(state)
            if record.get("state") != "recorded" or not isinstance(
                record.get("artifacts"), dict
            ):
                raise ValueError(
                    "interrupted native run requires owner recovery before another application session"
                )
            for relative, expected in record["artifacts"].items():
                path = directory / relative
                if (
                    not path.resolve().is_relative_to(directory.resolve())
                    or FileHash(path) != expected
                ):
                    raise ValueError(
                        "recorded native evidence changed after completion"
                    )
            recorded = True
        else:
            WriteJson(
                directory / "Request.json",
                {
                    "request_sha256": pin,
                    "revision": request["revision"],
                    "application": request["application"],
                    "run_id": request["run_id"],
                },
            )
            WriteJson(state, {"state": "running"})
        yield directory, recorded


# saved result digests preserve the original receipt custody when a connection is retried
def RecordRun(directory):
    artifacts = {
        path.relative_to(directory).as_posix(): FileHash(path)
        for path in sorted(directory.rglob("*.json"))
        if path.parent != directory or path.name == "Report.json"
    }
    if "Report.json" not in artifacts:
        raise ValueError("native result report is missing")
    WriteJson(directory / "State.json", {"state": "recorded", "artifacts": artifacts})
