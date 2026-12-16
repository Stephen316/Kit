# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import closing
from hashlib import sha256
import json
import re
import sqlite3

from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import owned_path
from InferenceGrid.Authoring.ReadNative import ReadBundle
from NativeAcceptance.Records import ReadBytes, ReadJson
from Records import digest


def AcceptedCapture(run, plan, case, archives):
    if ReadJson(run / "AuthoringRun.json")["plan_sha256"] != digest(plan):
        raise ValueError("authoring plan changed after scheduling")
    sample_id = "solidworks:" + digest(case)[:16]
    submissions = ReadJson(run / "AuthoringSubmissions.json")["submissions"]
    matches = [item for item in submissions if sample_id in item["samples"]]
    if len(matches) != 1 or len(matches[0]["capture"]) != 1:
        raise ValueError("expected one capture for this sample")
    job = matches[0]["capture"][0]
    store = owned_path(run, "Store")
    ledger = owned_path(store, "ledger.sqlite3")
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT id, kind, receipt, result, generation, fingerprint, definition_hash "
                         "FROM jobs WHERE id=? AND state='completed'", (job,)).fetchone()
    if row is None or row["kind"] != "capture.catalogue.solidworks.batch":
        raise ValueError("no completed native batch for checkpoint")

    def read(key, limit=1024 * 1024):
        if not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("invalid controller object identity")
        raw = ReadBytes(owned_path(store, "objects/" + key[:2] + "/" + key), limit)
        if sha256(raw).hexdigest() != key:
            raise ValueError("controller evidence hash mismatch")
        return raw

    receipt = json.loads(read(row["receipt"]))
    result = json.loads(read(row["result"]))
    records = result["result"]["records"]
    proof = records["cases"][sample_id]
    if (receipt["job_id"] != job or receipt["generation"] != row["generation"]
            or receipt["result_sha256"] != row["result"] or receipt["outcome"] != "completed"
            or receipt["fingerprint"] != row["fingerprint"]
            or records["execution"]["fingerprint"] != row["fingerprint"]
            or records["execution"]["definition_sha256"] != row["definition_hash"]
            or result["receipt"]["job_id"] != job or result["result"]["outcome"] != "completed"
            or records["application"] != "solidworks" or not records["source_pins"]
            or proof["case"] != case or proof["native_verified"] is not True
            or proof["verification_mode"] != "fresh_process"):
        raise ValueError("capture proof does not match the controller and measured case")
    role = proof["bundle_artifact"]
    descriptor = result["output_artifacts"][role]
    content = read(descriptor["sha256"], 256 * 1024 * 1024)
    if (len(content) != descriptor["size_bytes"] or proof["archives"] != records["bundles"][role]
            or ReadBundle(content, proof["archives"]) != archives):
        raise ValueError("reopened files differ from accepted controller archives")
    return dict(job=job, receipt_sha256=row["receipt"], result_sha256=row["result"],
                bundle_sha256=descriptor["sha256"])
