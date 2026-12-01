# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import base64
import hashlib
import json
from functools import partial
from pathlib import Path
import subprocess
import sys

from NativeAcceptance.Records import ReadBytes, ReadJson
from NativeAcceptance.VerifyBatch import VerifyBatch


# remote execution retains the same native verifier and returns all evidence without accepting model claims
def RunRemote(request):
    root = Path(request["root"]).expanduser().resolve(strict=True)
    revision = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    ).stdout.strip()
    if (
        request["version"] != 1
        or request["revision"] != revision
        or request["application"] not in ("fusion", "solidworks")
    ):
        raise ValueError(
            "remote verification requires the identical committed revision and supported application"
        )
    if not isinstance(request["samples"], list) or len(request["samples"]) > 1000:
        raise ValueError("remote native batch permits at most 1000 samples")
    dirty = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "status",
            "--porcelain",
            "--",
            "src",
            "Cli",
            "re/automation",
        ],
        check=True,
        capture_output=True,
        timeout=15,
    ).stdout
    if dirty:
        raise ValueError(
            "remote native verification requires clean SDK CLI and research sources"
        )
    from NativeAcceptance.RemoteStore import StoredRun

    with StoredRun(request) as (directory, recorded):
        if not recorded:
            RunSamples(root, request, directory)
        EmitReply(request, revision, directory)


# saved inputs are retained with the native run so interrupted work remains inspectable
def RunSamples(root, request, directory):
    samples = []
    for index, record in enumerate(request["samples"]):
        payload = base64.b64decode(record["source"], validate=True)
        if hashlib.sha256(payload).hexdigest() != record["sha256"]:
            raise ValueError("remote source digest mismatch")
        source = directory / (str(index) + ".source")
        source.write_bytes(payload)
        sample = {
            "path": record["path"],
            "sha256": record["sha256"],
            "configuration": record["configuration"],
            "load": partial(ReadBytes, source),
        }
        if record["neutral"] is not None:
            neutral = directory / (str(index) + ".json")
            content = base64.b64decode(record["neutral"], validate=True)
            if hashlib.sha256(content).hexdigest() != record["neutral_sha256"]:
                raise ValueError("remote neutral digest mismatch")
            neutral.write_bytes(content)
            sample.update(neutral_path=neutral, neutral_sha256=record["neutral_sha256"])
        samples.append(sample)
    report = directory / "Report.json"
    VerifyBatch(root, request["application"], samples, report, local_only=True)
    from NativeAcceptance.RemoteStore import RecordRun

    RecordRun(directory)


# replies replay exact saved artifacts after reconnect instead of rerunning the vendor process
def EmitReply(request, revision, directory):
    report = directory / "Report.json"
    artifacts = []
    total = 0
    for relative in ReadJson(directory / "State.json")["artifacts"]:
        path = directory / relative
        content = ReadBytes(path, 64 * 1024 * 1024)
        total += len(content)
        if total > 128 * 1024 * 1024:
            raise ValueError("native evidence exceeds 128 MiB")
        artifacts.append(
            {
                "path": path.relative_to(directory).as_posix(),
                "sha256": hashlib.sha256(content).hexdigest(),
                "content": base64.b64encode(content).decode("ascii"),
            }
        )
    sys.stdout.write(
        json.dumps(
            {
                "version": 1,
                "revision": revision,
                "application": request["application"],
                "artifacts": artifacts,
            },
            allow_nan=False,
        )
    )
