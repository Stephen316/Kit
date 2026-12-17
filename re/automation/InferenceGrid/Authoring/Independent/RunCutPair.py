# SPDX-License-Identifier: MIT
"""Resume only the frozen cut pair outside the working reader process."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent), str(here.parents[2])]
from ConditionalCutCycle import Run
from NativeAcceptance.Records import ReadBytes


def ProjectTargets(profile, proposal, registry_path, build, validation):
    if validation["status"] != "qualified_conditional_cut":
        return {}
    from WorkingQualifiedCut import ProjectWorkingCut

    frozen = validation["freeze"]
    targets = {}
    evidence = profile.get("working_evidence", {})
    findings = (proposal or {}).get("findings", [])
    sources = {}
    for entry in findings:
        sources.setdefault(entry["source"], []).append(entry)
    registry = Path(registry_path).resolve(strict=True)
    with closing(sqlite3.connect(registry.as_uri() + "?mode=ro", uri=True, isolation_level=None)) as db:
        for source, entries in sorted(sources.items()):
            result = dict(status="held", source=source, native_acceptance="not_established")
            targets[source] = result
            try:
                if source not in evidence:
                    raise ValueError("working cut has no pinned document and build receipts")
                target = evidence[source]
                raw = ReadBytes(Path(target["receipt"]).absolute())
                if sha256(raw).hexdigest() != target["receipt_sha256"]:
                    raise ValueError("working cut receipt digest changed")
                doc = json.loads(raw)
                path = Path(doc["source"]).resolve(strict=True)
                bound = [row for row in entries if row["document"] == doc["document"]
                         and row["reader_revision"] == doc["revision"]
                         and Path(row["working_path"]).resolve(strict=True) == path]
                owners = {row["owner"] for row in bound}
                if doc["sha256"] != source or len(owners) != 1:
                    raise ValueError("working cut receipt does not identify the planned owner")
                document = ReadBytes(Path(target["document"]).absolute())
                projection = ProjectWorkingCut(profile, frozen["path"], frozen["sha256"], db, doc,
                                               document, target.get("owner_evidence", ()), build=build)
                if projection["status"] != "held" and projection["owner"] not in owners:
                    raise ValueError("qualified projection has a different working cut owner")
                targets[source] = dict(result, **projection)
            except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, subprocess.SubprocessError) as error:
                result["reason"] = str(error)[:300]
    return targets


def RunPair(profile, proposal, path, build):
    for _ in range(3):
        receipt = Run(profile, proposal, Path(path), build=build, dispatch=profile["capture_budget"] > 0)
        if receipt["status"] != "progress":
            break
    if receipt["status"]=="held" and receipt.get("attempts")==0 and receipt.get("freeze"):
        from P04Admission import EvaluateAdmission
        try:
            registry=Path(path).resolve(strict=True)
            with closing(sqlite3.connect(registry.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
                admission=EvaluateAdmission(profile,proposal,db,build=build)
            admission.pop("pending_request",None)
            receipt["admission"]=admission
        except (ValueError,TypeError,KeyError,OSError,sqlite3.Error,subprocess.SubprocessError) as error:
            receipt["admission"]=dict(status="held",blockers=[str(error)[:300]],capture_authorized=False)
    receipt["targets"] = ProjectTargets(profile, proposal, path, build, receipt)
    return receipt


if __name__ == "__main__":
    print(json.dumps(RunPair(*json.load(sys.stdin)), allow_nan=False))
