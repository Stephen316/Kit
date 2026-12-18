# SPDX-License-Identifier: MIT
"""Attach separately pinned, source-bound hole research models to a working run."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from HoleDepthChallenge import Replay as ReplayDepth
from HoleTerminationTransfer import ReplayValidation
from HoleSupportLearning import Plan as SupportPlan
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
            def Base(model):
                value=dict(model);value.pop("support_status",None);Require(isinstance(value.get("fields"),dict),"research model fields missing");fields=dict(value["fields"]);fields.pop("support",None);value["fields"]=fields
                return value
            Require(Base(prior)==Base(item),"source research model changed")
            previous=prior.get("fields",{}).get("support",{})
            if previous.get("status")=="provisional":
                Require(item.get("fields",{}).get("support")==previous and item.get("support_status")==prior.get("support_status"),"qualified support changed")
                return dict(prior,artifact=path.name,sha256=hash_file(path))
            if prior==item:return dict(prior,artifact=path.name,sha256=hash_file(path))
    save(path,item)
    return dict(item,artifact=path.name,sha256=hash_file(path))


def Attach(learning,depth_challenge,termination_challenge,depth_result,termination_result,run,save,hash_file,working_reader,targets,support_challenge=None,support_result=None):
    result=dict(status="held",reason="qualified hole evidence unavailable",targets={},publication=False,native_acceptance="not_established")
    try:
        Require(isinstance(targets,dict) and all(Pin(pin) for pin in targets) and isinstance(working_reader,dict),"invalid hole model targets")
        Require(isinstance(termination_challenge,dict) and set(termination_challenge)=={"plan","sha256","training","status","sources","capture_authorized"}
                and termination_challenge["status"]=="prepared" and termination_challenge["capture_authorized"] is False,"termination challenge differs")
        tp=termination_challenge["plan"];sources=termination_challenge["sources"]
        ReplayValidation(tp,termination_challenge["sha256"],termination_challenge["training"])
        Require(isinstance(sources,list) and sources and len(set(sources))==len(sources) and all(Pin(s) for s in sources)
                and set(targets)<=set(sources),"hole challenge source roster differs")
        Require(tp["baseline"]==learning["baseline"] and tp["build"]==learning["build"],"hole termination scope differs")
        Require(isinstance(termination_result,dict) and termination_result.get("status")=="qualified_candidate"
                and termination_result.get("plan_sha256")==termination_challenge["sha256"] and Pin(termination_result.get("proof_sha256")),"independent termination qualification unavailable")
        use_depth=isinstance(depth_result,dict) and depth_result.get("status")=="validated"
        depth_pin=None
        if use_depth:
            Require(isinstance(depth_challenge,dict) and set(depth_challenge)=={"plan","sha256","status","sources","capture_authorized"}
                    and depth_challenge["status"]=="prepared" and depth_challenge["capture_authorized"] is False,"depth challenge differs")
            dp=depth_challenge["plan"];ReplayDepth(dp,depth_challenge["sha256"])
            Require(depth_challenge["sources"]==sources and dp["baseline"]==tp["baseline"] and dp["build"]==tp["build"]
                    and dp["source_revision"]==tp["source_revision"] and depth_result.get("plan_sha256")==depth_challenge["sha256"]
                    and Pin(depth_result.get("proof_sha256")),"independent depth qualification differs")
            depth_pin=depth_result["proof_sha256"]
        use_support=isinstance(support_result,dict) and support_result.get("status")=="qualified_candidate"
        support_pin=None
        if use_support:
            Require(isinstance(support_challenge,dict) and set(support_challenge)=={"plan","sha256","status","sources","capture_authorized"}
                    and support_challenge["status"]=="prepared" and support_challenge["capture_authorized"] is False,"support challenge differs")
            sp=support_challenge["plan"];SupportPlan(sp,support_challenge["sha256"])
            Require(support_challenge["sources"]==sources and sp["baseline"]==tp["baseline"] and sp["build"]==tp["build"]
                    and sp["source_revision"]==tp["source_revision"] and support_result.get("plan_sha256")==support_challenge["sha256"]
                    and Pin(support_result.get("proof_sha256")),"independent support qualification differs")
            support_pin=support_result["proof_sha256"]
        store=(Path(learning["store"]).absolute()/"Exposure.sqlite3");profiles=[];settings=[]
        def OwnerProfile(key,budget_max):
            profile=learning.get(key);Require(isinstance(profile,dict) and profile.get("qualification_only") is True
                and type(profile.get("capture_budget")) is int and 0<profile["capture_budget"]<=budget_max,"hole owner unavailable")
            profile=dict(profile)
            if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"hole exposure store differs")
            profile["store_path"]=str(store);config=Path(profile["config"]).absolute();settings.append(Read(config,profile["sha256"]));profiles.append(profile)
            return profile
        term_profile=OwnerProfile("hole_termination_owner",2)
        depth_profile=OwnerProfile("hole_depth_owner",4) if use_depth else None
        support_profile=OwnerProfile("hole_support_owner",4) if use_support else None
        roots=[Path(value["capture_root"]).absolute() for value in settings]
        Require(all(root==roots[0] for root in roots) and roots[0].resolve(strict=True)==roots[0]
                and all(v["capture_revision"]==tp["source_revision"] for v in settings),"hole capture checkout differs")
        root=roots[0];Worktree(root,tp["source_revision"]);entry=root/"re/automation/InferenceGrid/Authoring/Independent/RunHoleResearchModel.py"
        Require(entry.resolve(strict=True)==entry and entry.is_file(),"pinned hole model entrypoint missing")
        payload=dict(depth_profile=depth_profile,depth_challenge=depth_challenge if use_depth else None,termination_profile=term_profile,
                     termination_challenge=termination_challenge,working_reader=working_reader,targets=targets,
                     support_profile=support_profile,support_challenge=support_challenge if use_support else None)
        process=subprocess.run([sys.executable,"-I","-B",str(entry)],input=json.dumps(payload,allow_nan=False).encode(),capture_output=True,timeout=900)
        if process.returncode:
            lines=process.stderr.decode(errors="replace").strip().splitlines();raise ValueError(lines[-1][:300] if lines else "hole model binder failed")
        projection=json.loads(process.stdout);Require(isinstance(projection,dict) and projection.get("publication") is False
                and projection.get("native_acceptance")=="not_established","hole model result scope differs")
        Require(projection.get("status")=="complete" and set(projection["targets"])==set(targets)
                and projection.get("depth_proof_sha256")==depth_pin
                and projection.get("termination_proof_sha256")==termination_result["proof_sha256"]
                and (projection.get("support_proof_sha256") is None or projection.get("support_proof_sha256")==support_pin),"hole model proof or roster differs")
        for pin,item in projection["targets"].items():
            if item.get("status")=="research_model":
                att=item.get("build_attestation",{})
                Require(item.get("source")==pin and item.get("owner")==targets[pin]["owner"] and item.get("build")==learning["build"]
                        and item.get("publication") is False and item.get("native_acceptance")=="not_established"
                        and item.get("writeback")=="not_established" and att.get("source")==pin and att.get("build")==learning["build"]
                        and att.get("evidence"),"source-bound hole model differs")
                fields=item["fields"];Require(fields["diameter"].get("program_sha256")==projection["diameter_program_sha256"]
                    and fields["termination"].get("proof_sha256")==termination_result["proof_sha256"]
                    and (fields["depth"].get("status")!="provisional" or (depth_pin is not None and fields["depth"].get("proof_sha256")==depth_pin))
                    and (fields["support"].get("status")!="provisional" or (support_pin is not None
                         and projection.get("support_proof_sha256")==support_pin and fields["support"].get("proof_sha256")==support_pin)),"hole model field proof differs")
            else:Require(item.get("status")=="held","unexpected hole model target outcome")
        Worktree(root,tp["source_revision"])
        for profile,value in zip(profiles,settings,strict=True):Require(Read(Path(profile["config"]).absolute(),profile["sha256"])==value,"hole owner config changed")
        result.update(status="complete",reason="source-bound research models replayed",
                      targets={pin:Persist(run,save,hash_file,pin,item) for pin,item in projection["targets"].items()},
                      depth_proof_sha256=projection["depth_proof_sha256"],termination_proof_sha256=projection["termination_proof_sha256"],support_proof_sha256=projection["support_proof_sha256"],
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
