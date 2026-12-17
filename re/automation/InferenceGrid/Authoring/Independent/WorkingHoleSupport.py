# SPDX-License-Identifier: MIT
"""Attach bounded hole support qualification work to a working run."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[3])]
from OperationFields import Require,ReadBytes
from ProgressCapture import Read,Worktree
from Records import digest


ARTIFACT="HoleSupportCycle.json"
ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError)
ROLES=("training_a","training_b","validation_a","validation_b")


def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)


def Attach(learning,support_challenge,run,save,hash_file):
    if not support_challenge:return None
    result=dict(status="held",reason="hole support qualification is disabled",capture_authorized=False,
                registry_admission=False,publication=False,native_acceptance="not_established")
    try:
        Require(isinstance(support_challenge,dict) and set(support_challenge)=={"plan","sha256","status","sources","capture_authorized"}
                and support_challenge["status"]=="prepared" and support_challenge["capture_authorized"] is False
                and Pin(support_challenge["sha256"]) and digest(support_challenge["plan"])==support_challenge["sha256"],"hole support challenge changed")
        plan=support_challenge["plan"];sources=support_challenge["sources"]
        Require(isinstance(sources,list) and sources and all(Pin(s) for s in sources) and len(set(sources))==len(sources),"invalid hole support source roster")
        Require(plan.get("baseline")==learning["baseline"] and plan.get("build")==learning["build"]
                and plan.get("mode")=="qualification" and plan.get("capture_authorized") is False,"hole support challenge scope differs")
        result.update(plan_sha256=support_challenge["sha256"],sources=sources)
        profile=learning.get("hole_support_owner")
        if not isinstance(profile,dict) or profile.get("automatic") is not True or profile.get("capture_budget",0)==0:
            return Persist(result,run,save,hash_file)
        Require(profile.get("qualification_only") is True and type(profile.get("capture_budget")) is int
                and 0<profile["capture_budget"]<=4,"invalid qualification owner")
        profile=dict(profile);store=(Path(learning["store"]).absolute()/"Exposure.sqlite3")
        if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"qualification exposure store differs")
        profile["store_path"]=str(store)
        config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
        Require(type(settings.get("hole_support_qualification_budget")) is int
                and settings["hole_support_qualification_budget"]==profile["capture_budget"]
                and settings.get("hole_support_qualification_capture_authorized") is True,"qualification capture is not explicitly enabled by the pinned owner")
        root=Path(settings["capture_root"]).absolute()
        Require(root.resolve(strict=True)==root and settings["capture_revision"]==plan["source_revision"],"qualification capture checkout differs")
        Worktree(root,settings["capture_revision"])
        entry=root/"re/automation/InferenceGrid/Authoring/Independent/RunHoleSupportCycle.py"
        Require(entry.resolve(strict=True)==entry and entry.is_file(),"pinned qualification entrypoint missing")
        payload=json.dumps(dict(profile=profile,plan=plan,plan_sha256=support_challenge["sha256"]),allow_nan=False).encode()
        seen=set();steps=[];terminal=None
        for _ in range(5):
            child=subprocess.run([sys.executable,"-I","-B",str(entry)],input=payload,capture_output=True,timeout=900)
            if child.returncode:
                lines=child.stderr.decode(errors="replace").strip().splitlines()
                raise ValueError(lines[-1][:300] if lines else "hole support cycle failed")
            value=json.loads(child.stdout)
            Require(isinstance(value,dict) and value.get("capture_authorized") is False,"unexpected qualification authority")
            status=value.get("status")
            if status!="progress":terminal=value;break
            role=value.get("role");stage=value.get("stage");receipt=value.get("receipt")
            Require(role in ROLES and stage in ("captured","recovered_report") and isinstance(receipt,dict)
                    and Pin(receipt.get("claim_sha256")) and Pin(receipt.get("report_sha256")),"invalid qualification progress")
            Require(role not in seen and (not seen or ROLES.index(role)>max(ROLES.index(r) for r in seen)),"qualification cycle made no progress")
            seen.add(role);steps.append(value)
        Worktree(root,settings["capture_revision"])
        Require(Read(config,profile["sha256"])==settings,"qualification owner config changed")
        if terminal is None:
            result.update(reason="qualification cycle reached its no-progress bound",steps=steps)
        elif terminal.get("status")=="held":
            result.update(reason=str(terminal.get("reason","qualification cycle held"))[:300],steps=steps)
        elif terminal.get("status")=="qualified_candidate":
            Require(terminal.get("publication") is False and Pin(terminal.get("proof_sha256")),"invalid qualification proof receipt")
            proof=Path(terminal["proof_path"]).absolute();owner=Path(profile["directory"]).absolute()
            Require(owner.resolve(strict=True)==owner and proof.parent==owner and proof.name=="HoleSupportQualification.json"
                    and proof.resolve(strict=True)==proof,"qualification proof path changed")
            proof_raw=ReadBytes(proof);Require(sha256(proof_raw).hexdigest()==terminal["proof_sha256"],"qualification proof changed")
            evidence=json.loads(proof_raw);Require(evidence.get("status")=="qualified_candidate"
                    and evidence.get("plan_sha256")==support_challenge["sha256"] and evidence.get("publication") is False
                    and evidence.get("native_acceptance")=="not_established" and ReadBytes(proof)==proof_raw,"qualification proof scope differs")
            result.update(status="qualified_candidate",reason="independent source-bound support challenge passed",
                          proof_path=str(proof),proof_sha256=terminal["proof_sha256"],steps=steps)
        else:raise ValueError("unexpected hole support cycle outcome")
        return Persist(result,run,save,hash_file)
    except ERRORS as error:
        result.update(status="held",reason=str(error)[:300])
        return result


def Persist(result,run,save,hash_file):
    run=Path(run).absolute();Require(run.resolve(strict=True)==run and run.is_dir(),"working run directory changed")
    path=run/ARTIFACT
    if path.exists() or path.is_symlink():
        prior=json.loads(ReadBytes(path))
        if prior.get("status")=="qualified_candidate":
            Require(result.get("status")=="qualified_candidate" and result.get("plan_sha256")==prior.get("plan_sha256")
                    and result.get("proof_sha256")==prior.get("proof_sha256"),"qualified working evidence changed")
            return dict(prior,artifact=path.name,sha256=hash_file(path))
    save(path,result)
    return dict(result,artifact=path.name,sha256=hash_file(path))
