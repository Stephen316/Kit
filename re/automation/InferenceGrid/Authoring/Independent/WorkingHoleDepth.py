# SPDX-License-Identifier: MIT
"""Attach a bounded guarded depth cycle to a working run."""
import json
import subprocess
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from OperationFields import Require,ReadBytes
from ProgressCapture import Read,Worktree
from HoleDepthChallenge import Replay

ROLES=("training_a","training_b","validation_a","validation_b")
ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError)

def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)

def Attach(learning,challenge,run,save,hash_file):
    if not challenge:return None
    result=dict(status="held",reason="depth qualification is disabled",capture_authorized=False,publication=False,native_acceptance="not_established")
    try:
        Require(isinstance(challenge,dict) and set(challenge)=={"plan","sha256","status","sources","capture_authorized"}
                and challenge["status"]=="prepared" and challenge["capture_authorized"] is False,"depth challenge differs")
        plan=challenge["plan"];pin=challenge["sha256"];sources=challenge["sources"];Replay(plan,pin)
        Require(isinstance(sources,list) and sources and len(set(sources))==len(sources) and all(Pin(s) for s in sources),"invalid depth working sources")
        Require(plan["baseline"]==learning["baseline"] and plan["build"]==learning["build"],"depth challenge scope differs")
        result.update(plan_sha256=pin,sources=sources)
        profile=learning.get("hole_depth_owner")
        if not isinstance(profile,dict) or profile.get("automatic") is not True or profile.get("capture_budget",0)==0:
            return Persist(result,run,save,hash_file)
        Require(profile.get("qualification_only") is True and type(profile.get("capture_budget")) is int and 0<profile["capture_budget"]<=4,"invalid depth owner")
        profile=dict(profile);store=(Path(learning["store"]).absolute()/"Exposure.sqlite3")
        if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"depth exposure store differs")
        profile["store_path"]=str(store);config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
        Require(settings.get("hole_depth_qualification_capture_authorized") is True and type(settings.get("hole_depth_qualification_budget")) is int
                and settings["hole_depth_qualification_budget"]==profile["capture_budget"],"depth qualification is not explicitly enabled")
        root=Path(settings["capture_root"]).absolute();Require(root.resolve(strict=True)==root and settings["capture_revision"]==plan["source_revision"],"depth capture checkout differs")
        Worktree(root,settings["capture_revision"]);entry=root/"re/automation/InferenceGrid/Authoring/Independent/RunHoleDepthCycle.py"
        Require(entry.resolve(strict=True)==entry and entry.is_file(),"pinned depth cycle entrypoint missing")
        payload=json.dumps(dict(profile=profile,plan=plan,plan_sha256=pin,sources=sources),allow_nan=False).encode()
        seen=set();steps=[];terminal=None
        for _ in range(5):
            child=subprocess.run([sys.executable,"-I","-B",str(entry)],input=payload,capture_output=True,timeout=900)
            if child.returncode:
                lines=child.stderr.decode(errors="replace").strip().splitlines();raise ValueError(lines[-1][:300] if lines else "depth cycle failed")
            value=json.loads(child.stdout);Require(isinstance(value,dict) and value.get("capture_authorized") is False,"unexpected depth authority")
            if value.get("status")!="progress":terminal=value;break
            role=value.get("role");receipt=value.get("receipt")
            Require(role in ROLES and value.get("stage") in ("captured","recovered_report") and isinstance(receipt,dict)
                    and Pin(receipt.get("claim_sha256")) and Pin(receipt.get("report_sha256")),"invalid depth progress")
            Require(role not in seen and (not seen or ROLES.index(role)>max(ROLES.index(r) for r in seen)),"depth cycle made no progress")
            seen.add(role);steps.append(value)
        Worktree(root,settings["capture_revision"]);Require(Read(config,profile["sha256"])==settings,"depth owner config changed")
        if terminal is None:result.update(reason="depth cycle reached its no-progress bound",steps=steps)
        elif terminal.get("status")=="held":result.update(reason=str(terminal.get("reason","depth cycle held"))[:300],steps=steps)
        elif terminal.get("status")=="validated":
            proof=Path(terminal["proof_path"]).absolute();owner=Path(profile["directory"]).absolute()
            Require(owner.resolve(strict=True)==owner and proof.parent==owner and proof.name=="HoleDepthQualification.json"
                    and proof.resolve(strict=True)==proof and Pin(terminal.get("proof_sha256")),"depth proof path differs")
            from hashlib import sha256
            raw=ReadBytes(proof);Require(sha256(raw).hexdigest()==terminal["proof_sha256"] and ReadBytes(proof)==raw,"depth proof changed")
            result.update(status="validated",reason="independent depth controls replayed",proof_path=str(proof),proof_sha256=terminal["proof_sha256"],steps=steps)
        else:raise ValueError("unexpected depth cycle outcome")
        return Persist(result,run,save,hash_file)
    except ERRORS as error:
        result.update(status="held",reason=str(error)[:300]);return result

def Persist(result,run,save,hash_file):
    run=Path(run).absolute();Require(run.resolve(strict=True)==run and run.is_dir(),"working run directory changed")
    path=run/"HoleDepthCycle.json"
    if path.exists() or path.is_symlink():
        prior=json.loads(ReadBytes(path))
        if prior.get("status")=="validated":
            Require(result.get("status")=="validated" and result.get("plan_sha256")==prior.get("plan_sha256")
                    and result.get("proof_sha256")==prior.get("proof_sha256"),"validated depth evidence changed")
            return dict(prior,artifact=path.name,sha256=hash_file(path))
    save(path,result)
    return dict(result,artifact=path.name,sha256=hash_file(path))
