# SPDX-License-Identifier: MIT
"""Attach bounded explicit-face calibration to a working research run."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from HoleFaceOccurrenceChallenge import Replay,ROLES
from OperationFields import Require,ReadBytes
from ProgressCapture import Read,Worktree
from Records import digest

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,subprocess.SubprocessError)

def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)


def Attach(learning,challenge,run,save,hash_file):
    if not challenge:return None
    result=dict(status="held",reason="face occurrence calibration is disabled",capture_authorized=False,
                hole_occurrence="not_established",publication=False,native_acceptance="not_established")
    try:
        Require(isinstance(challenge,dict) and set(challenge)=={"status","plan","sha256","capture_authorized"}
                and challenge["status"]=="prepared" and challenge["capture_authorized"] is False,"face challenge differs")
        plan=challenge["plan"];pin=challenge["sha256"];Replay(plan,pin)
        Require(plan["baseline"]==learning["baseline"] and plan["build"]==learning["build"],"face challenge scope differs")
        result["plan_sha256"]=pin;profile=learning.get("face_occurrence_owner")
        if not isinstance(profile,dict) or profile.get("automatic") is not True or profile.get("capture_budget",0)==0:
            return Persist(result,run,save,hash_file)
        Require(profile.get("qualification_only") is True and type(profile.get("capture_budget")) is int
                and 0<profile["capture_budget"]<=4,"invalid face calibration owner")
        profile=dict(profile);store=(Path(learning["store"]).absolute()/"Exposure.sqlite3")
        if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"face exposure store differs")
        profile["store_path"]=str(store);config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
        Require(settings.get("face_occurrence_calibration_capture_authorized") is True
                and type(settings.get("face_occurrence_calibration_budget")) is int
                and settings["face_occurrence_calibration_budget"]==profile["capture_budget"],"face calibration is not explicitly enabled")
        root=Path(settings["capture_root"]).absolute();Require(root.resolve(strict=True)==root and settings["capture_revision"]==plan["source_revision"],"face capture checkout differs")
        Worktree(root,settings["capture_revision"]);entry=root/"re/automation/InferenceGrid/Authoring/Independent/RunHoleFaceOccurrence.py"
        Require(entry.resolve(strict=True)==entry and entry.is_file(),"pinned face owner entrypoint missing")
        payload=json.dumps(dict(profile=profile,plan=plan,plan_sha256=pin),allow_nan=False).encode()
        seen=set();steps=[];terminal=None
        for _ in range(5):
            child=subprocess.run([sys.executable,"-I","-B",str(entry)],input=payload,capture_output=True,timeout=900)
            if child.returncode:
                lines=child.stderr.decode(errors="replace").strip().splitlines();raise ValueError(lines[-1][:300] if lines else "face calibration failed")
            value=json.loads(child.stdout);Require(isinstance(value,dict) and value.get("capture_authorized") is False,"unexpected face authority")
            if value.get("status")!="progress":terminal=value;break
            role=value.get("role");receipt=value.get("receipt")
            Require(role in ROLES and value.get("stage") in ("captured","recovered_report") and isinstance(receipt,dict)
                    and Pin(receipt.get("claim_sha256")) and Pin(receipt.get("report_sha256")),"invalid face calibration progress")
            Require(role not in seen and (not seen or ROLES.index(role)>max(ROLES.index(r) for r in seen)),"face calibration made no progress")
            seen.add(role);steps.append(value)
        Worktree(root,settings["capture_revision"]);Require(Read(config,profile["sha256"])==settings,"face owner config changed")
        if terminal is None:result.update(reason="face calibration reached its no-progress bound",steps=steps)
        elif terminal.get("status")=="held":result.update(reason=str(terminal.get("reason","face calibration held"))[:300],steps=steps)
        elif terminal.get("status")=="p04_calibration_only":
            path=Path(terminal["proof_path"]).absolute();owner=Path(profile["directory"]).absolute()
            Require(owner.resolve(strict=True)==owner and path.parent==owner and path.name=="FaceOccurrenceCalibration.json"
                    and path.resolve(strict=True)==path and Pin(terminal.get("proof_sha256")),"face proof path differs")
            raw=ReadBytes(path);Require(sha256(raw).hexdigest()==terminal["proof_sha256"],"face proof changed")
            proof=json.loads(raw);model=proof["model"]
            Require(proof.get("status")=="p04_calibration_only" and proof.get("plan_sha256")==pin
                    and proof.get("hole_occurrence")=="not_established" and proof.get("publication") is False
                    and proof.get("native_acceptance")=="not_established" and model.get("scope")=="p04-explicit-face-only"
                    and model.get("relation")=="native_face_id_equals_typed_cap_occurrence" and digest(model)==proof.get("model_sha256")
                    and Pin(proof.get("training_sha256")) and ReadBytes(path)==raw,"face proof scope differs")
            result.update(status="p04_calibration_only",reason="independent P04 face calibration replayed",
                          proof_path=str(path),proof_sha256=terminal["proof_sha256"],model_sha256=proof["model_sha256"],steps=steps)
        else:raise ValueError("unexpected face calibration outcome")
        return Persist(result,run,save,hash_file)
    except ERRORS as error:
        result.update(status="held",reason=str(error)[:300]);return result


def Persist(result,run,save,hash_file):
    run=Path(run).absolute();Require(run.resolve(strict=True)==run and run.is_dir(),"working run directory changed")
    path=run/"FaceOccurrenceCycle.json";Require(not path.is_symlink(),"redirected face cycle artifact")
    if path.exists():
        prior=json.loads(ReadBytes(path))
        if prior.get("status")=="p04_calibration_only":
            Require(result.get("status")=="p04_calibration_only" and result.get("plan_sha256")==prior.get("plan_sha256")
                    and result.get("proof_sha256")==prior.get("proof_sha256"),"face calibration proof changed")
            return dict(prior,artifact=path.name,sha256=hash_file(path))
    save(path,result)
    return dict(result,artifact=path.name,sha256=hash_file(path))
