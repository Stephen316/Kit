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
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from shutil import which
import tempfile

from NativeAcceptance.Records import ReadBytes, ReadJson, WriteJson


# configured hosts keep native applications on supported systems while clients remain portable
def RemoteBatch(root, application, samples, output):
    config_path = Path.home() / ".kit/verification/Hosts.json"
    if not config_path.exists():
        return None
    if os.name == "posix" and config_path.stat().st_mode & 0o077:
        raise ValueError("native host configuration must be owner private")
    config = json.loads(ReadBytes(config_path, 65536))
    if (
        not isinstance(config, dict)
        or set(config) != {"version", "hosts"}
        or config["version"] != 1
    ):
        raise ValueError("native hosts require version 1 and hosts")
    if not isinstance(config["hosts"], dict):
        raise ValueError("native hosts must be an application mapping")
    host = config["hosts"].get(application)
    if host is None:
        return None
    if not isinstance(host, dict) or set(host) != {
        "host",
        "checkout",
        "python",
        "timeout_seconds",
    }:
        raise ValueError(
            "native host requires host checkout python and timeout_seconds"
        )
    if (
        not isinstance(host["host"], str)
        or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9@._-]{0,253}", host["host"]) is None
    ):
        raise ValueError("native SSH host must be a hostname or SSH config alias")
    if host["python"] not in ("python", "python3", "python3.14"):
        raise ValueError("native host python must select an installed Python command")
    if (
        not isinstance(host["checkout"], str)
        or not 1 <= len(host["checkout"]) <= 4096
        or not host["checkout"].isprintable()
    ):
        raise ValueError("native host checkout must be bounded printable text")
    if (
        type(host["timeout_seconds"]) is not int
        or not 1 <= host["timeout_seconds"] <= 86400
    ):
        raise ValueError("native host timeout must be between 1 and 86400 seconds")
    revision = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    ).stdout.strip()
    records = []
    total = 0
    for sample in samples:
        payload = sample["load"]()
        if hashlib.sha256(payload).hexdigest() != sample["sha256"]:
            raise ValueError("remote verification source differs from its receipt")
        neutral = (
            ReadBytes(sample["neutral_path"], 64 * 1024 * 1024)
            if sample.get("neutral_path") is not None
            else None
        )
        if (
            neutral is not None
            and hashlib.sha256(neutral).hexdigest() != sample["neutral_sha256"]
        ):
            raise ValueError("remote neutral document differs from its receipt")
        total += len(payload) + (len(neutral) if neutral is not None else 0)
        if total > 128 * 1024 * 1024:
            raise ValueError("remote native batch exceeds 128 MiB input budget")
        records.append(
            {
                "path": sample["path"],
                "sha256": sample["sha256"],
                "configuration": sample.get("configuration"),
                "source": base64.b64encode(payload).decode("ascii"),
                "neutral": (
                    None
                    if neutral is None
                    else base64.b64encode(neutral).decode("ascii")
                ),
                "neutral_sha256": sample.get("neutral_sha256"),
            }
        )
    request = {
        "version": 1,
        "run_id": hashlib.sha256(str(output.absolute()).encode()).hexdigest(),
        "root": host["checkout"],
        "revision": revision,
        "application": application,
        "samples": records,
    }
    ssh = which("ssh")
    if ssh is None:
        raise ValueError("OpenSSH client is required for remote native verification")
    command = [
        ssh,
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=15",
        "--",
        host["host"],
        host["python"],
        "-m",
        "KitCli.NativeWorker",
    ]
    with tempfile.TemporaryFile() as response:
        result = subprocess.run(
            command,
            input=json.dumps(request).encode(),
            stdout=response,
            stderr=subprocess.PIPE,
            timeout=host["timeout_seconds"],
            check=False,
        )
        if result.returncode:
            raise ValueError(
                "remote native verifier failed: "
                + result.stderr.decode("utf-8", errors="replace")[-2048:]
            )
        response.seek(0)
        raw = response.read(256 * 1024 * 1024 + 1)
    if len(raw) > 256 * 1024 * 1024:
        raise ValueError("remote verification evidence exceeds its budget")
    reply = json.loads(raw)
    if (
        reply["version"] != 1
        or reply["revision"] != revision
        or reply["application"] != application
    ):
        raise ValueError(
            "remote verification response does not bind the requested revision and application"
        )
    evidence = Path(
        tempfile.mkdtemp(prefix=output.stem + ".Remote-", dir=output.parent)
    )
    artifact_names = set()
    for artifact in reply["artifacts"]:
        relative = PurePosixPath(artifact["path"])
        if (
            relative.is_absolute()
            or not relative.parts
            or any(
                part in (".", "..") or ":" in part or "\\" in part
                for part in relative.parts
            )
        ):
            raise ValueError("remote evidence path escapes its output directory")
        artifact_names.add(relative.as_posix())
        content = base64.b64decode(artifact["content"], validate=True)
        if hashlib.sha256(content).hexdigest() != artifact["sha256"]:
            raise ValueError("remote evidence hash mismatch")
        target = evidence.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(content)
    report = ReadJson(evidence / "Report.json")
    if report["source_revision"] != revision or report["application"] != application:
        raise ValueError(
            "remote report does not bind its source revision and application"
        )
    report["remote_host"] = host["host"]
    report["remote_report"] = str(evidence / "Report.json")
    report["remote_report_sha256"] = hashlib.sha256(
        (evidence / "Report.json").read_bytes()
    ).hexdigest()

    def rebase(value):
        if isinstance(value, dict):
            return {
                key: (
                    evidence.name + "/" + item
                    if key == "path"
                    and isinstance(item, str)
                    and item in artifact_names
                    else rebase(item)
                )
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [rebase(item) for item in value]
        return value

    report = rebase(report)
    if report.get("evidence_directory"):
        report["evidence_directory"] = (
            evidence.name + "/" + report["evidence_directory"]
        )
    WriteJson(output, report)
    return report
