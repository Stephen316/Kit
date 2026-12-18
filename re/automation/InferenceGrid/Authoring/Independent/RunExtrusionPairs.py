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

def PreflightHeld(profile,batch,recipe,receipt,admission):
    from WorkingExtrusionCapture import ReplayPlans
    from ProgressCapture import Read
    # A stopped owner may reproduce its offline plans, never start capture.
    if (admission["status"]!="held" or admission.get("plan_proof")!="unavailable"
            or admission["guard"]["live_controller_attempts"]
            or not any(row.get("candidate")==recipe and
                       row.get("training_comparison",{}).get("status")=="training_replay_match"
                       for rows in batch["extrusions"]["targets"].values() for row in rows)
            or not all(case["planned_ownership_proven"] and case["disjoint"]
                       and case["native"]["state"]=="reserved_inactive" for case in admission["cases"])):
        return False
    path=Path(receipt["path"])
    settings=Read(Path(profile["config"]),profile["sha256"])
    identity=[receipt["sha256"],profile["sha256"],admission["snapshot"],settings["capture_revision"]]
    for name in ("ReconcileCapturePins.py","ReplayChallenges.py","PrepareExtrusionCapture.py"):
        identity.append(sha256((here/name).read_bytes()).hexdigest())
    key=sha256(json.dumps(identity).encode()).hexdigest()
    stop=path.parent/("PlanHold-"+key+".json")
    if stop.exists():
        receipt["plan_replay"]=dict(status="held",reason="unchanged plan replay previously failed",
                                     capture_authorized=False)
        return False
    proof=ReplayPlans(profile,path,receipt["sha256"],batch["capture_root"])
    receipt["plan_replay"]=proof
    if proof["status"]!="plan_compatible":
        with stop.open("x",encoding="utf-8") as stream:
            json.dump(proof,stream)
        return False
    return True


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
            if PreflightHeld(profile,batch,recipe,receipt,admission):
                admission = Evaluate(profile,receipt["path"],receipt["sha256"],reservations,registry,
                                     working_reader=spec["working_reader"],cached_only=True)
                if admission["status"]!="held" or admission["plan_proof"]!="cached":
                    raise ValueError("extrusion owner or replay proof changed during offline preparation")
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
