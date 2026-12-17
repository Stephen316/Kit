# SPDX-License-Identifier: MIT
"""Use the working SDK in a process separate from the retained training SDK."""
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from hashlib import sha256

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from ProgressCapture import Worktree

def EligiblePairs(spec, batch, registry):
    from ExtrusionAdmission import Evaluate

    profile = spec.get("extrusion_owner")
    intents = batch["extrusions"].get("intents", {})
    eligible = {}
    if not profile:
        return eligible
    reservations = Path(spec["extrusion_intents"]) / "Reservations.sqlite3"
    for recipe, receipt in intents.items():
        if receipt.get("status") != "reserved_inactive":
            continue
        try:
            admission = Evaluate(profile, receipt["path"], receipt["sha256"], reservations, registry,
                                 working_reader=spec["working_reader"], cached_only=True)
        except (ValueError, KeyError, TypeError, OSError, RuntimeError, sqlite3.Error, subprocess.SubprocessError) as error:
            admission = dict(status="held", blockers=[str(error)[:240]], capture_authorized=False)
        receipt["eligibility"] = admission
        if admission["status"] == "held":
            receipt["admission"] = admission
            receipt["validation"] = dict(status="held", reason="; ".join(admission["blockers"])[:300])
        elif admission["status"] in {"prepared_inactive", "sealed_evidence", "needs_plan_replay"}:
            eligible[recipe] = receipt
    return eligible


if __name__=="__main__":
    spec,batch,registry=json.load(sys.stdin)
    reader=spec["working_reader"]
    root=Path(reader["root"]).resolve(strict=True)
    Worktree(root,reader["revision"])
    manifest=root/"re/automation/Corpus.json"
    if sha256(manifest.read_bytes()).hexdigest()!=reader["manifest_sha256"]:
        raise ValueError("working SDK manifest changed")
    sys.path.insert(0,str(root/"src"))
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(root/"src"):
        raise ValueError("wrong working SDK")
    from WorkingExtrusionCapture import RunPairs
    eligible = EligiblePairs(spec,batch,registry)
    if eligible:
        RunPairs(spec,dict(batch,extrusions=dict(batch["extrusions"],intents=eligible)),registry)
    from WorkingBlind import ProcessBlind
    ProcessBlind(spec,batch,registry,working_root=root)
    Worktree(root,reader["revision"])
    print(json.dumps(batch["extrusions"],allow_nan=False))
