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


def Targets(learning,documents,hole_profiles,snapshot,sources=None):
    from WorkingReports import LookupReports
    Require(Pin(snapshot) and isinstance(documents,dict) and isinstance(hole_profiles,dict),"invalid working hole target inputs")
    if sources is not None:
        Require(isinstance(sources,list) and all(Pin(pin) for pin in sources) and len(set(sources))==len(sources),"invalid working source roster")
    reports=None
    targets={};held={};seen_documents={}
    entries=[entry for entry in documents.values() if isinstance(entry,dict)]
    for entry in sorted(entries,key=lambda item:str(item.get("source",""))):
        pin=entry.get("sha256")
        if not Pin(pin) or (sources is not None and pin not in sources) or not entry.get("strict") or not entry.get("hole_owners"):
            continue
        try:
            row=hole_profiles.get("targets",{}).get(pin)
            if isinstance(row,dict) and row.get("status")=="held":
                raise ValueError(str(row.get("reason","hole profile held"))[:240])
            Require(isinstance(row,dict) and row.get("status")=="provisional" and row.get("source")==pin
                    and row.get("build")==learning["build"] and row.get("build_basis")=="source_attestation"
                    and row.get("publication") is False and row.get("native_acceptance")=="not_established"
                    and row.get("program_sha256")==hole_profiles["program"]["sha256"],"hole profile evidence is not source-attested")
            Require(len(entry["hole_owners"])==1 and row["fields"]["feature"]==entry["hole_owners"][0],"working hole owner differs")
            Require(Pin(entry.get("document")),"working hole document pin missing")
            path=Path(entry["source"]).absolute();raw=ReadBytes(path)
            Require(sha256(raw).hexdigest()==pin,"working hole source changed")
            evidence=row.get("build_evidence")
            Require(isinstance(evidence,list) and evidence and all(isinstance(e,dict) and e.get("source")==pin
                    and e.get("build")==learning["build"] and e.get("provenance") in ("retained","owner_report")
                    and Pin(e.get("checkpoint")) and Pin(e.get("native")) for e in evidence),"working hole build evidence differs")
            expected={e.get("report") for e in evidence if e["provenance"]=="owner_report"}
            Require(all(Pin(report) for report in expected),"working hole owner report pin missing")
            descriptors={}
            if expected:
                if reports is None:
                    reports=LookupReports(learning,snapshot,[d["sha256"] for d in entries if Pin(d.get("sha256"))])
                for descriptor in reports(pin):
                    if descriptor.get("report_sha256") in expected:
                        descriptors[descriptor["claim"]]=descriptor
                Require({d["report_sha256"] for d in descriptors.values()}==expected,"working hole owner claims unavailable")
            prior=seen_documents.setdefault(pin,entry.get("document"))
            Require(prior==entry.get("document"),"duplicate source has differing working documents")
            if pin not in held and pin not in targets:
                targets[pin]=dict(path=str(path),owner_evidence=[descriptors[k] for k in sorted(descriptors)])
        except ERRORS as error:
            targets.pop(pin,None);held[pin]=dict(status="held",reason=str(error)[:300],publication=False,native_acceptance="not_established")
    return dict(targets=targets,held=held)



def CompareFaceSidecar(profile,plan,pin,entry,root,settings,config,proof_pin):
    try:
        payload=json.dumps(dict(profile=profile,plan=plan,plan_sha256=pin,face_identity=True),allow_nan=False).encode()
        child=subprocess.run([sys.executable,"-I","-B",str(entry)],input=payload,capture_output=True,timeout=900)
        if child.returncode:
            lines=child.stderr.decode(errors="replace").strip().splitlines();raise ValueError(lines[-1][:300] if lines else "face comparison failed")
        value=json.loads(child.stdout)
        Require(isinstance(value,dict) and value.get("publication") is False and value.get("native_acceptance")=="not_established"
                and value.get("native_to_archive_correspondence")=="not_established","invalid face comparison scope")
        if value.get("status")=="complete":
            Require(value.get("plan_sha256")==pin and value.get("support_proof_sha256")==proof_pin
                    and isinstance(value.get("roles"),dict) and set(value["roles"])==set(ROLES),"face comparison proof differs")
            for role in ROLES:
                group=value["roles"][role];Require(isinstance(group,dict) and isinstance(group.get("samples"),list) and group["samples"]
                    and isinstance(group.get("receipt"),dict) and Pin(group["receipt"].get("claim_sha256"))
                    and Pin(group["receipt"].get("report_sha256")),"face comparison sample roster differs")
                Require(all(isinstance(row,dict) and Pin(row.get("source")) and row.get("status") in ("observed","held")
                            and row.get("native_to_archive_correspondence")=="not_established" and row.get("publication") is False
                            and row.get("native_acceptance")=="not_established" for row in group["samples"]),"face comparison sample scope differs")
        else:Require(value.get("status")=="held","unexpected face comparison result")
        return value
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],native_to_archive_correspondence="not_established",publication=False,native_acceptance="not_established")
    finally:
        Worktree(root,settings["capture_revision"]);Require(Read(config,profile["sha256"])==settings,"qualification owner config changed")


def PersistFace(value,run,save,hash_file):
    if value.get("status")!="complete":return value
    run=Path(run).absolute();Require(run.resolve(strict=True)==run and run.is_dir(),"working run directory changed")
    path=run/"HoleSupportFaceIdentity.json";Require(not path.is_symlink(),"redirected face comparison artifact")
    if path.exists():
        prior=json.loads(ReadBytes(path));Require(prior==value,"face comparison evidence changed")
        return dict(value,artifact=path.name,sha256=hash_file(path))
    save(path,value)
    return dict(value,artifact=path.name,sha256=hash_file(path))

def Attach(learning,support_challenge,run,save,hash_file,working_reader=None,targets=None):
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
        Require((working_reader is None)==(targets is None),"working reader and targets must be supplied together")
        if targets is not None:
            Require(isinstance(working_reader,dict) and isinstance(targets,dict) and set(targets)<=set(sources)
                    and all(Pin(pin) for pin in targets),"invalid qualified working targets")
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
            result["face_identity_comparison"]=CompareFaceSidecar(profile,plan,support_challenge["sha256"],entry,root,settings,config,terminal["proof_sha256"])
            if targets is not None:
                projection_payload=json.dumps(dict(profile=profile,plan=plan,plan_sha256=support_challenge["sha256"],
                                                   working_reader=working_reader,targets=targets),allow_nan=False).encode()
                child=subprocess.run([sys.executable,"-I","-B",str(entry)],input=projection_payload,capture_output=True,timeout=600)
                if child.returncode:
                    lines=child.stderr.decode(errors="replace").strip().splitlines()
                    raise ValueError(lines[-1][:300] if lines else "qualified hole projection failed")
                projection=json.loads(child.stdout)
                Require(isinstance(projection,dict) and projection.get("publication") is False
                        and projection.get("native_acceptance")=="not_established","invalid qualified projection authority")
                if projection.get("status")=="complete":
                    Require(projection.get("proof_sha256")==terminal["proof_sha256"] and set(projection["targets"])==set(targets)
                            and all(row.get("status") in ("provisional","held") and row.get("publication") is False
                                    and row.get("native_acceptance")=="not_established" for row in projection["targets"].values()),
                            "qualified projection scope differs")
                    for pin,row in projection["targets"].items():
                        if row["status"]=="provisional":
                            attestation=row.get("build_attestation",{})
                            Require(row.get("source")==pin and row.get("proof_sha256")==terminal["proof_sha256"]
                                    and Pin(row.get("graph_sha256")) and attestation.get("source")==pin
                                    and attestation.get("build")==plan["build"] and attestation.get("evidence"),
                                    "qualified projection source attestation differs")
                else:
                    Require(projection.get("status")=="held","unexpected qualified projection outcome")
                Worktree(root,settings["capture_revision"])
                Require(Read(config,profile["sha256"])==settings,"qualification owner config changed")
                result["support_projection"]=projection
        else:raise ValueError("unexpected hole support cycle outcome")
        comparison=result.pop("face_identity_comparison",None)
        receipt=Persist(result,run,save,hash_file)
        if comparison is not None:
            try:receipt["face_identity_comparison"]=PersistFace(comparison,run,save,hash_file)
            except ERRORS as error:
                receipt["face_identity_comparison"]=dict(status="held",reason=str(error)[:300],native_to_archive_correspondence="not_established",publication=False,native_acceptance="not_established")
        return receipt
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
            if "support_projection" in prior:
                if "support_projection" in result:
                    Require(result["support_projection"]==prior["support_projection"],"qualified working projection changed")
                return dict(prior,artifact=path.name,sha256=hash_file(path))
            if "support_projection" not in result:
                return dict(prior,artifact=path.name,sha256=hash_file(path))
    save(path,result)
    return dict(result,artifact=path.name,sha256=hash_file(path))
