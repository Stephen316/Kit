# SPDX-License-Identifier: MIT
"""Replay completed draft jobs offline in disposable sessions, never into the ledger."""
import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from hashlib import sha256

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Records import digest
from InferenceGrid.Authoring.EditContrasts import RULE, PlanContrasts


def replay(root, job, snapshot, revision, discover):
    with tempfile.TemporaryDirectory() as directory:
        session = Path(directory).resolve()
        (session/"inputs").mkdir()
        (session/"work").mkdir()
        job["tool_version"] = revision
        if discover:
            job["rule_version"] = RULE
        snapshot["definition_hash"] = digest(job)
        fingerprint = digest(snapshot)
        inputs = {}
        for role, info in snapshot["inputs"].items():
            pin = info["sha256"]
            if len(pin) != 64 or set(pin) - set("0123456789abcdef"):
                raise ValueError("invalid input pin")
            raw = (root/"Store"/"objects"/pin[:2]/pin).read_bytes()
            if sha256(raw).hexdigest() != pin:
                raise ValueError("changed retained object")
            inputs[role] = dict(info, path="inputs/"+pin)
            (session/"inputs"/pin).write_bytes(raw)
        packet = dict(session_version=1, job=job, inputs=inputs, dependencies=snapshot["dependencies"],
                      fingerprint=fingerprint, result="result.json", work="work")
        (session/"job.json").write_text(json.dumps(packet))
        subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("DecodeWorker.py")),
                        str(session)], check=True)
        output = json.loads((session/"result.json").read_bytes())
        records = output["records"]
        if (records["portable_complete"] is not False or records["status"] != "decode_unresolved"
                or output["artifacts"] or records["execution"]["fingerprint"] != fingerprint):
            raise ValueError("unqualified replay crossed a publication boundary")
        if not discover:
            if "edit_differentials" in records:
                raise ValueError("unmarked replay entered discovery")
            return
        row, = records["edit_differentials"]
        if row["status"] != "needs_independent_counterexample" or row["recipe"] != "draft-neutral":
            raise ValueError("expected an unresolved draft experiment")
        matches = [(x["timeline_index"], x["offset"]) for x in row["numeric_matches"]
                   if x["parameter"] == "angle_deg" and x["transform"] == "radians"]
        if len(set(matches)) < 2:
            raise ValueError("draft ambiguity was lost")
        return row, dict(result=digest(output), matches=matches, candidates=len(row["candidates"]),
                    sources=row["sources"])


def main(root):
    repo = Path(__file__).resolve().parents[4]
    def git(*args):
        return subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()
    if git("status","--porcelain","--","src","re/automation"):
        raise ValueError("clean reader and worker sources required")
    revision = git("rev-parse","HEAD")
    plan = json.loads((root/"AuthoringPlan.json").read_bytes())
    summary = json.loads((root/"CatalogueResult.json").read_bytes())
    exposed = json.loads((repo/"re/automation/Acceptance/EditDifferentials/Discovery.json").read_bytes())["discovery"]
    if plan["mode"] == "holdout":
        raise ValueError("holdout replay forbidden")
    evidence = {}
    rows = []
    seen = set()
    uri = (root/"Store"/"ledger.sqlite3").as_uri()+"?mode=ro"
    with sqlite3.connect(uri,uri=True) as db:
        for key, sample in sorted(plan["samples"].items()):
            if sample["case"].get("recipe") != "draft-neutral":
                continue
            entry = summary["samples"][key]
            if entry["native_verified"] is not True:
                raise ValueError("expected verified draft cases")
            link = entry["jobs"][-1]
            definition, snapshot, original = db.execute(
                "SELECT definition,snapshot,fingerprint FROM jobs WHERE id=? AND result=? AND state='completed'",
                (link["id"],link["result"])).fetchone()
            if digest(json.loads(snapshot)) != original:
                raise ValueError("changed source snapshot")
            if key not in exposed or original != exposed[key]["original"]:
                raise ValueError("outside already exposed draft snapshots")
            if not rows:
                replay(root,json.loads(definition),json.loads(snapshot),revision,False)
            row,result = replay(root,json.loads(definition),json.loads(snapshot),revision,True)
            if result["sources"] != exposed[key]["sources"]:
                raise ValueError("outside exposed source roster")
            rows.append((key,result["result"],row))
            pins = set(result["sources"].values())
            if seen & pins:
                raise ValueError("repeated draft source")
            seen.update(pins)
            evidence[key] = dict(result, original=original)
    if len(evidence) < 3 or len({tuple(x["matches"]) for x in evidence.values()}) != 1:
        raise ValueError("insufficient agreement across draft controls")
    contrasts = list(PlanContrasts(rows))
    if (len(contrasts) != 1 or len(contrasts[0]["remaining"]) != 2 or contrasts[0]["steps"]
            or contrasts != list(PlanContrasts(reversed(rows))) or contrasts[0]["qualified"]):
        raise ValueError("unresolved draft hypotheses were lost")
    if contrasts[0].get("operation_field") != "D1" or contrasts[0].get("reader_location") != (26,1073):
        raise ValueError("expected retained operation reader agreement across exposed draft saves")
    print(json.dumps(dict(contrasts=contrasts,revision=revision, saves=len(seen), discovery=evidence),sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
