# SPDX-License-Identifier: MIT
"""Attach bounded termination qualification to a working run."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]
from HoleTerminationTransfer import ReplayValidation
from WorkingHoleDepth import Targets
from OperationFields import Require,ReadBytes
from ProgressCapture import Read,Worktree
from Records import digest

ROLES=("validation_a","validation_b")
ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,subprocess.SubprocessError)

def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)


def Attach(learning,challenge,run,save,hash_file,working_reader=None,targets=None):
    if not challenge:return None
    result=dict(status="held",reason="termination qualification is disabled",capture_authorized=False,publication=False,native_acceptance="not_established")
    try:
        Require(isinstance(challenge,dict) and set(challenge)=={"plan","sha256","training","status","sources","capture_authorized"}
                and challenge["status"]=="prepared" and challenge["capture_authorized"] is False,"termination challenge differs")
        plan=challenge["plan"];pin=challenge["sha256"];training=challenge["training"];sources=challenge["sources"]
        ReplayValidation(plan,pin,training)
        Require(isinstance(sources,list) and sources and len(set(sources))==len(sources) and all(Pin(s) for s in sources),"invalid termination working sources")
        Require(plan["baseline"]==learning["baseline"] and plan["build"]==learning["build"],"termination challenge scope differs")
        Require((working_reader is None)==(targets is None),"working reader and targets must be supplied together")
        if targets is not None:
            Require(isinstance(working_reader,dict) and isinstance(targets,dict) and set(targets)<=set(sources) and all(Pin(p) for p in targets),"invalid termination working targets")
        result.update(plan_sha256=pin,sources=sources)
        profile=learning.get("hole_termination_owner")
        if not isinstance(profile,dict) or profile.get("automatic") is not True or profile.get("capture_budget",0)==0:
            return Persist(result,run,save,hash_file)
        Require(profile.get("qualification_only") is True and type(profile.get("capture_budget")) is int and 0<profile["capture_budget"]<=2,"invalid termination owner")
        profile=dict(profile);store=(Path(learning["store"]).absolute()/"Exposure.sqlite3")
        if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"termination exposure store differs")
        profile["store_path"]=str(store);config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
        Require(settings.get("hole_termination_qualification_capture_authorized") is True and type(settings.get("hole_termination_qualification_budget")) is int
                and settings["hole_termination_qualification_budget"]==profile["capture_budget"],"termination qualification is not explicitly enabled")
        root=Path(settings["capture_root"]).absolute();Require(root.resolve(strict=True)==root and settings["capture_revision"]==plan["source_revision"],"termination capture checkout differs")
        Worktree(root,settings["capture_revision"]);entry=root/"re/automation/InferenceGrid/Authoring/Independent/RunHoleTerminationCycle.py"
        Require(entry.resolve(strict=True)==entry and entry.is_file(),"pinned termination entrypoint missing")
        payload=json.dumps(dict(profile=profile,plan=plan,plan_sha256=pin,training=training,sources=sources),allow_nan=False).encode()
        seen=set();steps=[];terminal=None
        for _ in range(3):
            child=subprocess.run([sys.executable,"-I","-B",str(entry)],input=payload,capture_output=True,timeout=900)
            if child.returncode:
                lines=child.stderr.decode(errors="replace").strip().splitlines();raise ValueError(lines[-1][:300] if lines else "termination cycle failed")
            value=json.loads(child.stdout);Require(isinstance(value,dict) and value.get("capture_authorized") is False,"unexpected termination authority")
            if value.get("status")!="progress":terminal=value;break
            role=value.get("role");receipt=value.get("receipt")
            Require(role in ROLES and value.get("stage") in ("captured","recovered_report") and isinstance(receipt,dict)
                    and Pin(receipt.get("claim_sha256")) and Pin(receipt.get("report_sha256")),"invalid termination progress")
            Require(role not in seen and (not seen or ROLES.index(role)>max(ROLES.index(r) for r in seen)),"termination cycle made no progress")
            seen.add(role);steps.append(value)
        Worktree(root,settings["capture_revision"]);Require(Read(config,profile["sha256"])==settings,"termination owner config changed")
        if terminal is None:result.update(reason="termination cycle reached its no-progress bound",steps=steps)
        elif terminal.get("status")=="held":result.update(reason=str(terminal.get("reason","termination cycle held"))[:300],steps=steps)
        elif terminal.get("status")=="qualified_candidate":
            path=Path(terminal["proof_path"]).absolute();owner=Path(profile["directory"]).absolute()
            Require(owner.resolve(strict=True)==owner and path.parent==owner and path.name=="HoleTerminationQualification.json"
                    and path.resolve(strict=True)==path and Pin(terminal.get("proof_sha256")),"termination proof path differs")
            raw=ReadBytes(path);Require(sha256(raw).hexdigest()==terminal["proof_sha256"],"termination proof changed")
            evidence=json.loads(raw);proof=evidence["proof"]
            Require(evidence.get("capture_authorized") is False and digest(proof)==evidence["sha256"]
                    and proof.get("status")=="qualified_candidate" and proof.get("plan_sha256")==pin
                    and proof.get("program_sha256")==plan["program_sha256"] and proof.get("publication") is False
                    and proof.get("native_acceptance")=="not_established" and ReadBytes(path)==raw,"termination proof scope differs")
            result.update(status="qualified_candidate",reason="independent termination controls replayed",proof_path=str(path),proof_sha256=terminal["proof_sha256"],steps=steps)
            if targets is not None:
                projection_payload=json.dumps(dict(profile=profile,plan=plan,plan_sha256=pin,training=training,sources=sources,working_reader=working_reader,targets=targets),allow_nan=False).encode()
                child=subprocess.run([sys.executable,"-I","-B",str(entry)],input=projection_payload,capture_output=True,timeout=900)
                if child.returncode:
                    lines=child.stderr.decode(errors="replace").strip().splitlines();raise ValueError(lines[-1][:300] if lines else "termination projection failed")
                projection=json.loads(child.stdout)
                Require(isinstance(projection,dict) and projection.get("publication") is False and projection.get("native_acceptance")=="not_established","invalid termination projection")
                if projection.get("status")=="complete":
                    Require(projection.get("proof_sha256")==terminal["proof_sha256"] and projection.get("program_sha256")==plan["program_sha256"]
                            and set(projection["targets"])==set(targets),"termination projection proof or roster differs")
                    for source,row in projection["targets"].items():
                        if row.get("status")=="provisional":
                            att=row.get("build_attestation",{})
                            Require(row.get("source")==source and row.get("owner")==targets[source]["owner"]
                                    and row.get("proof_sha256")==terminal["proof_sha256"] and row.get("program_sha256")==plan["program_sha256"]
                                    and row.get("termination") in ("blind","through_all") and att.get("source")==source
                                    and att.get("build")==plan["build"] and att.get("evidence"),"termination projection attestation differs")
                        else:Require(row.get("status")=="held","unexpected termination target outcome")
                else:Require(projection.get("status")=="held","unexpected termination projection outcome")
                Worktree(root,settings["capture_revision"]);Require(Read(config,profile["sha256"])==settings,"termination owner config changed")
                result["termination_projection"]=projection
        else:raise ValueError("unexpected termination cycle outcome")
        return Persist(result,run,save,hash_file)
    except ERRORS as error:
        result.update(status="held",reason=str(error)[:300]);return result


def Persist(result,run,save,hash_file):
    run=Path(run).absolute();Require(run.resolve(strict=True)==run and run.is_dir(),"working run directory changed")
    path=run/"HoleTerminationCycle.json"
    if path.exists() or path.is_symlink():
        prior=json.loads(ReadBytes(path))
        if prior.get("status")=="qualified_candidate":
            Require(result.get("status")=="qualified_candidate" and result.get("plan_sha256")==prior.get("plan_sha256")
                    and result.get("proof_sha256")==prior.get("proof_sha256"),"qualified termination proof changed")
            old=prior.get("termination_projection")
            if isinstance(old,dict) and old.get("status")=="complete":
                new=result.get("termination_projection",{})
                if new.get("status")!="complete":return dict(prior,artifact=path.name,sha256=hash_file(path))
                Require(set(new["targets"])==set(old["targets"]) and all(
                    new["targets"][key]==value for key,value in old["targets"].items() if value.get("status")=="provisional"),"qualified termination projection changed")
            if "termination_projection" not in result:return dict(prior,artifact=path.name,sha256=hash_file(path))
    save(path,result)
    return dict(result,artifact=path.name,sha256=hash_file(path))
