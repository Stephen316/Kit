# SPDX-License-Identifier: MIT
"""Plan only explicitly budgeted document inputs and rehydrate accepted dependencies."""
from hashlib import sha256
from json import dumps

from CaptureTools.Catalogue.SolidWorks.DocumentStages import Identity, NextDocumentBatch
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from InferenceGrid.Authoring.ReadNative import ReadNative
from InferenceInputs import parse_metadata, read_input, read_json_input
from Records import digest


def DocumentSamples(requests):
    parts = NextDocumentBatch(requests, [])["cases"]
    cases = parts + [ValidateSolid(request) for request in requests]
    return {"solidworks:" + digest(case)[:16]: {
        "application": "solidworks", "case": {"id": digest(case)[:16], **case}
    } for case in cases}


def Partition(samples, limit):
    documents = [s for s in samples if s["case"].get("document_kind", "part") != "part"]
    if not documents:
        return [samples[i:i+limit] for i in range(0, len(samples), limit)]
    expected = DocumentSamples([s["case"] for s in documents])
    actual = {s["sample"]: {"application": "solidworks", "case": {
        "id": digest(s["case"])[:16], **s["case"]}} for s in samples}
    if expected != actual or len(actual) != len(samples):
        raise ValueError("document plan must budget exactly the shared parts and requested documents")
    parts = [s for s in samples if s not in documents]
    return [parts[i:i+limit] for i in range(0, len(parts), limit)] + [[s] for s in documents]


def BindParents(batch, owners):
    edges = {}
    for i, dep in enumerate(batch[0]["case"].get("prerequisites", [])):
        job, role = owners[dep["recipe"], dep["case"]]
        edges[f"parent.{i}"] = {"dependency": job}
        edges[f"report.{i}"] = {"dependency": job, "artifact": "report"}
        edges[f"part.{i}"] = {"dependency": job, "artifact": role}
    return edges


def RestoreParents(session, packet, samples, pins):
    inputs = packet["inputs"]
    docs = [s["case"] for s in samples if s["case"].get("document_kind", "part") != "part"]
    if not docs:
        if set(inputs) != {"cases"} or packet["dependencies"]:
            raise ValueError("part batch cannot consume document dependencies")
        return None
    if len(samples) != 1:
        raise ValueError("each document requires a separate dependent batch")
    case = ValidateSolid(docs[0])
    parts = {Identity(c): c for c in NextDocumentBatch(docs, [])["cases"]}
    schedule = read_json_input(session, inputs["cases"])
    if schedule.get("schema_version") != 2 or schedule["samples"] != samples:
        raise ValueError("unbound document schedule")
    roles = {"cases"}
    parents, reports = set(), []
    for i, dep in enumerate(case["prerequisites"]):
        keys = [f"{kind}.{i}" for kind in ("parent", "report", "part")]
        roles.update(keys)
        accepted, report, bundle = [inputs[k] for k in keys]
        parent = accepted["binding"]["dependency"]
        parents.add(parent)
        if (accepted["binding"] != {"dependency": parent} or
                report["binding"] != {"dependency": parent, "artifact": "report"} or
                bundle["binding"].get("dependency") != parent):
            raise ValueError("mixed prerequisite dependencies")
        result = read_json_input(session, accepted)
        receipt = result["receipt"]
        if (receipt["job_id"] != parent or receipt["kind"] != "capture.catalogue.solidworks.batch"
                or receipt["exit_status"] != 0 or receipt["signal"] is not None
                or receipt["stop_reason"] is not None or receipt["orphan"] is not False):
            raise ValueError("parent capture did not exit cleanly")
        records = result["result"]["records"]
        part = parts[dep["recipe"], dep["case"]]
        proof = records["cases"]["solidworks:" + dep["case"]]
        if (not pins or records.get("source_pins") != pins or records.get("fixture_only")
                or records["execution"]["tool_version"] != packet["job"]["tool_version"]
                or records["application"] != "solidworks" or proof["case"] != part
                or proof.get("native_verified") is not True or "native_rejection" in proof
                or proof.get("verification_mode") != "fresh_process"
                or proof["bundle_artifact"] != bundle["binding"]["artifact"]):
            raise ValueError("unverified or stale document prerequisite")
        raw = read_input(session, report, 64 * 1024 * 1024)
        if result["output_artifacts"]["report"] != {"size_bytes": len(raw), "sha256": sha256(raw).hexdigest()}:
            raise ValueError("prerequisite report differs from accepted manifest")
        rows = parse_metadata(raw)["cases"]
        scheduled = [{"sample": "solidworks:" + digest(r["case"])[:16], "case": r["case"]} for r in rows]
        expected = digest(dict(schema_version=2, samples=scheduled, host_sha256=schedule["host_sha256"]))
        if records["execution"]["input_sha256"] != {"cases": expected}:
            raise ValueError("parent host or scheduled batch differs")
        index, = [i for i, r in enumerate(rows) if r["case"] == part]
        if proof["bundle_artifact"] != f"bundle.{index}":
            raise ValueError("case and bundle order disagree")
        row = rows[index]
        files = ReadNative(session, {"inputs": {"native.accepted": accepted, "bundle": bundle}})
        name = part["recipe"] + "-solidworks-baseline-a.SLDPRT"
        data = files[name]
        cfg = (dumps(part, sort_keys=True, allow_nan=False) + "\n").encode()
        if (row["configuration_sha256"] != sha256(cfg).hexdigest()
                or row["measurements"]["configured_case"] != part):
            raise ValueError("prerequisite configuration changed")
        folder = session / "work" / f"Parent{i}"
        folder.mkdir(mode=0o700)
        (folder / "ConfiguredCase.json").write_bytes(cfg)
        target = folder / part["recipe"]
        target.mkdir()
        (target / "receipt.json").write_bytes(dumps(row["receipt"], allow_nan=False).encode())
        archive = target / name
        archive.write_bytes(data)
        item, = [a for a in row["archives"] if a["file"] == name]
        reports.append({**row, "archives": [{**item, "path": str(archive)}]})
    if roles != set(inputs) or parents != set(packet["dependencies"]):
        raise ValueError("document dependency roster differs")
    stage = NextDocumentBatch(docs, reports)
    if stage["cases"] != docs or stage["held"]:
        raise ValueError("document stage is not ready")
    return stage["sources"]
