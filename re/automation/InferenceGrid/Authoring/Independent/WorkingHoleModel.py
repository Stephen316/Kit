# SPDX-License-Identifier: MIT
"""Attach separately pinned, source-bound hole research models to a working run."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from HoleDepthChallenge import Replay as ReplayDepth
from HoleTerminationTransfer import ReplayValidation
from OperationFields import Require,ReadBytes
from ProgressCapture import Read,Worktree

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,subprocess.SubprocessError)

def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)


def Persist(run,save,hash_file,pin,item):
    run=Path(run).absolute();Require(run.resolve(strict=True)==run and run.is_dir() and Pin(pin),"invalid model artifact scope")
    path=run/("HoleResearchModel-"+pin+".json");Require(not path.is_symlink(),"redirected model artifact")
    if path.exists():
        prior=json.loads(ReadBytes(path))
        if prior.get("status")=="research_model":
            if item.get("status")!="research_model":return item
            Require(prior==item,"source research model changed")
            return dict(item,artifact=path.name,sha256=hash_file(path))
    save(path,item)
    return dict(item,artifact=path.name,sha256=hash_file(path))


def Attach(learning,depth_challenge,termination_challenge,depth_result,termination_result,run,save,hash_file,working_reader,targets):
    result=dict(status="held",reason="qualified hole evidence unavailable",targets={},publication=False,native_acceptance="not_established")
    try:
        Require(isinstance(targets,dict) and all(Pin(pin) for pin in targets) and isinstance(working_reader,dict),"invalid hole model targets")
        Require(isinstance(depth_challenge,dict) and set(depth_challenge)=={"plan","sha256","status","sources","capture_authorized"}
                and isinstance(termination_challenge,dict) and set(termination_challenge)=={"plan","sha256","training","status","sources","capture_authorized"}
                and depth_challenge["status"]==termination_challenge["status"]=="prepared"
                and depth_challenge["capture_authorized"] is termination_challenge["capture_authorized"] is False,"hole challenges differ")
        dp=depth_challenge["plan"];tp=termination_challenge["plan"];sources=depth_challenge["sources"]
        ReplayDepth(dp,depth_challenge["sha256"]);ReplayValidation(tp,termination_challenge["sha256"],termination_challenge["training"])
        Require(isinstance(sources,list) and sources and len(set(sources))==len(sources) and all(Pin(s) for s in sources)
                and sources==termination_challenge["sources"] and set(targets)<=set(sources),"hole challenge source rosters differ")
        Require(dp["baseline"]==tp["baseline"]==learning["baseline"] and dp["build"]==tp["build"]==learning["build"]
                and dp["source_revision"]==tp["source_revision"],"hole challenge scope differs")
        Require(isinstance(depth_result,dict) and depth_result.get("status")=="validated" and depth_result.get("plan_sha256")==depth_challenge["sha256"]
                and Pin(depth_result.get("proof_sha256")) and isinstance(termination_result,dict) and termination_result.get("status")=="qualified_candidate"
                and termination_result.get("plan_sha256")==termination_challenge["sha256"] and Pin(termination_result.get("proof_sha256")),"independent hole qualifications unavailable")
        store=(Path(learning["store"]).absolute()/"Exposure.sqlite3");profiles=[];settings=[]
        for key,budget_max in (("hole_depth_owner",4),("hole_termination_owner",2)):
            profile=learning.get(key);Require(isinstance(profile,dict) and profile.get("qualification_only") is True
                and type(profile.get("capture_budget")) is int and 0<profile["capture_budget"]<=budget_max,"hole owner unavailable")
            profile=dict(profile)
            if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"hole exposure store differs")
            profile["store_path"]=str(store);config=Path(profile["config"]).absolute();settings.append(Read(config,profile["sha256"]));profiles.append(profile)
        roots=[Path(value["capture_root"]).absolute() for value in settings]
        Require(roots[0]==roots[1] and roots[0].resolve(strict=True)==roots[0]
                and all(v["capture_revision"]==dp["source_revision"] for v in settings),"hole capture checkout differs")
        root=roots[0];Worktree(root,dp["source_revision"]);entry=root/"re/automation/InferenceGrid/Authoring/Independent/RunHoleResearchModel.py"
        Require(entry.resolve(strict=True)==entry and entry.is_file(),"pinned hole model entrypoint missing")
        payload=dict(depth_profile=profiles[0],depth_challenge=depth_challenge,termination_profile=profiles[1],
                     termination_challenge=termination_challenge,working_reader=working_reader,targets=targets)
        process=subprocess.run([sys.executable,"-I","-B",str(entry)],input=json.dumps(payload,allow_nan=False).encode(),capture_output=True,timeout=900)
        if process.returncode:
            lines=process.stderr.decode(errors="replace").strip().splitlines();raise ValueError(lines[-1][:300] if lines else "hole model binder failed")
        projection=json.loads(process.stdout);Require(isinstance(projection,dict) and projection.get("publication") is False
                and projection.get("native_acceptance")=="not_established","hole model result scope differs")
        Require(projection.get("status")=="complete" and set(projection["targets"])==set(targets)
                and projection.get("depth_proof_sha256")==depth_result["proof_sha256"]
                and projection.get("termination_proof_sha256")==termination_result["proof_sha256"],"hole model proof or roster differs")
        for pin,item in projection["targets"].items():
            if item.get("status")=="research_model":
                att=item.get("build_attestation",{})
                Require(item.get("source")==pin and item.get("owner")==targets[pin]["owner"] and item.get("build")==learning["build"]
                        and item.get("publication") is False and item.get("native_acceptance")=="not_established"
                        and item.get("writeback")=="not_established" and att.get("source")==pin and att.get("build")==learning["build"]
                        and att.get("evidence"),"source-bound hole model differs")
                fields=item["fields"];Require(fields["diameter"].get("program_sha256")==projection["diameter_program_sha256"]
                    and fields["termination"].get("proof_sha256")==termination_result["proof_sha256"]
                    and (fields["depth"].get("status")!="provisional" or fields["depth"].get("proof_sha256")==depth_result["proof_sha256"]),"hole model field proof differs")
            else:Require(item.get("status")=="held","unexpected hole model target outcome")
        Worktree(root,dp["source_revision"])
        for profile,value in zip(profiles,settings,strict=True):Require(Read(Path(profile["config"]).absolute(),profile["sha256"])==value,"hole owner config changed")
        result.update(status="complete",reason="source-bound research models replayed",
                      targets={pin:Persist(run,save,hash_file,pin,item) for pin,item in projection["targets"].items()},
                      depth_proof_sha256=projection["depth_proof_sha256"],termination_proof_sha256=projection["termination_proof_sha256"],
                      diameter_program_sha256=projection["diameter_program_sha256"])
    except ERRORS as error:
        result["reason"]=str(error)[:300]
        if isinstance(targets,dict):
            for pin in targets:
                if Pin(pin):
                    item=dict(status="held",reason=result["reason"],publication=False,native_acceptance="not_established")
                    try:result["targets"][pin]=Persist(run,save,hash_file,pin,item)
                    except ERRORS:result["targets"][pin]=item
    return result
