# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import subprocess
import sys


def Boundary(guard, expected):
    raw = (guard / "Status.json").read_bytes()
    state = json.loads(raw)
    if ((guard / "Stop.json").exists() or sha256(raw).hexdigest() != expected
            or state["status"] not in ("settled", "failed") or state["pending_capture_batches"]
            or state["reason"] != "no eligible progress-qualified successor cohort"
            or state.get("adopted_supervisors") or not state["cohorts"]):
        raise ValueError("native owner boundary changed")
    for entry in state["cohorts"]:
        ledger = Path(entry["run"]) / "Store/ledger.sqlite3"
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
            if db.execute("select 1 from attempts where ended is null limit 1").fetchone():
                raise ValueError("controller still owns a live attempt")
    return expected


def Capture(config, directory):
    settings = json.loads(config.read_bytes())
    request = json.loads((directory / "Request.json").read_bytes())
    root = Path(settings["capture_root"]).resolve(strict=True)
    revision = settings["capture_revision"]
    if (subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() != revision
            or subprocess.check_output(["git", "-C", root, "status", "--porcelain", "--untracked-files=all"])):
        raise ValueError("capture worktree changed")
    data = Path(settings["host"]).read_bytes()
    host = json.loads(data)
    if sha256(data).hexdigest() != settings["host_sha256"] or host["verification_mode"] != "fresh_process":
        raise ValueError("native host changed")
    case = request["case"]
    if case["recipe"] != "revolve-two-direction" or set(case["parameters"]) != {"angle1_deg", "angle2_deg", "height_mm"}:
        raise ValueError("outside supported discriminator")
    sys.path[:0] = [str(root / "re/automation"), str(root / "src")]
    from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch

    def Check():
        return Boundary(config.parent, request["snapshot"])

    Check()
    with (directory / "Admission.json").open("x") as stream:
        json.dump(dict(case=case, revision=revision, host_sha256=settings["host_sha256"],
                       snapshot=request["snapshot"]), stream)
    reports = RunSolidBatch([case], directory / "Native", host, Revision=revision, WaitCheck=Check)
    Check()
    report, = reports
    if ("native_rejection" in report or report["verification_mode"] != "fresh_process"
            or report["case"]["recipe"] != case["recipe"]
            or any(report["case"]["parameters"][k] != v for k, v in case["parameters"].items())):
        raise ValueError(str(report.get("native_rejection", "discriminator mismatch")))
    with (directory / "Report.json").open("x") as stream:
        json.dump(report, stream, default=str)


if __name__ == "__main__":
    Capture(Path(sys.argv[1]), Path(sys.argv[2]))
