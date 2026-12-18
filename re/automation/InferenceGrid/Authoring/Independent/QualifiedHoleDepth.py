# SPDX-License-Identifier: MIT
"""Replay qualified hole-depth evidence and project only matching source-owned scalars."""
import json
import math
import sqlite3
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

here=Path(__file__).resolve().parent
if __name__=="__main__":sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]

from BlindBuildAttestation import Attest
from HoleDepthCycle import State
import HoleDepthOwner as Owner
from OperationFields import Decode,ReadBytes,Require
from ProgressCapture import Read,Worktree
from Records import digest

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,sqlite3.Error,subprocess.SubprocessError)

def Worker(reader,targets,model,excluded):
    root=Path(reader["root"]).resolve(strict=True);Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json");Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    from convert.adapters.solidworks import SldprtArchive
    from HoleDepthLearning import Inputs
    output={}
    for pin,target in targets.items():
        try:
            path=Path(target["path"]).absolute();raw=ReadBytes(path);Require(sha256(raw).hexdigest()==pin,"working source changed")
            resolved=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
            Require("archive:"+pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,"working source overlaps qualification controls")
            row=Inputs(raw);Require(row["owner"]==target["owner"],"working hole owner differs")
            row["build"]=model["build"];fields=Decode(model,row)
            Require(set(fields)=={"depth_m"},"qualified model has unexpected fields")
            scalar=fields["depth_m"]
            Require(scalar.get("unit")=="m" and type(scalar.get("value")) in (int,float) and math.isfinite(scalar["value"]) and scalar["value"]>0,"invalid hole depth")
            Require(ReadBytes(path)==raw,"working source changed")
            output[pin]=dict(status="typed_candidate",source=pin,owner=row["owner"],signature=row["signature"],fields=fields,
                             publication=False,native_acceptance="not_established")
        except ERRORS as error:
            output[pin]=dict(status="held",reason=str(error)[:240],publication=False,native_acceptance="not_established")
    Require(ReadBytes(root/"re/automation/Corpus.json")==manifest,"working reader manifest changed");Worktree(root,reader["revision"])
    return output


def Project(profile,prepared,working_reader,targets):
    try:
        Require(isinstance(targets,dict),"invalid working target roster")
        scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope);used=State(profile,prepared,scope)
        Require(all(role in used and used[role][0]=="complete" for role in Owner.ROLES),"depth qualification controls incomplete")
        output=scope["output"];manifest_path=output/"HoleDepthPrepared.json";manifest=Read(manifest_path)
        Require(set(manifest)=={"prepared","sources"} and manifest["prepared"]==prepared and isinstance(manifest["sources"],list)
                and set(targets)<=set(manifest["sources"]),"depth frozen working roster differs")
        model_path=output/"HoleDepthTrainingModel.json";proof_path=output/"HoleDepthQualification.json"
        Owner.CheckFile(manifest_path);Owner.CheckFile(model_path);Owner.CheckFile(proof_path)
        trained=Owner.Evidence(profile,prepared);proof=Owner.Evidence(profile,prepared,validate=True)
        Require(Read(model_path)==trained and Read(proof_path)==proof,"depth qualification evidence changed")
        frozen=trained["frozen"];validation=proof["validation"];model=frozen["model"]
        Require(frozen.get("status")=="training_candidate" and frozen.get("plan_sha256")==prepared["plan_sha256"]
                and frozen.get("publication") is False and frozen.get("native_acceptance")=="not_established"
                and trained["sha256"]==digest(frozen) and proof["sha256"]==trained["sha256"] and proof["frozen"]==frozen
                and validation.get("status")=="qualified_candidate" and validation.get("plan_sha256")==prepared["plan_sha256"]
                and validation.get("model_sha256")==trained["sha256"] and validation.get("model")==model
                and validation.get("publication") is False and validation.get("native_acceptance")=="not_established"
                and model.get("recipe")=="hole-depth-qualification" and model.get("build")==prepared["build"]
                and set(model.get("bindings",{}))=={"depth_m"},"depth model is not qualified")
        proof_raw=ReadBytes(proof_path);proof_pin=sha256(proof_raw).hexdigest()
        excluded=set(frozen["training_tokens"])|set(validation["validation_tokens"]);attestations={};held={}
        for pin,target in targets.items():
            try:
                Require(isinstance(pin,str) and len(pin)==64 and all(c in '0123456789abcdef' for c in pin),"invalid source pin")
                Require(isinstance(target,dict) and set(target)<={"path","owner","owner_evidence"} and {"path","owner"}<=set(target)
                        and isinstance(target["owner"],str) and target["owner"],"invalid working hole target")
                att=Attest(target["path"],pin,scope["store"],prepared["plan"]["baseline"],target.get("owner_evidence",()))
                Require(att["build"]==prepared["build"],"working source build differs from qualified model")
                attestations[pin]=att
            except ERRORS as error:held[pin]=dict(status="held",reason=str(error)[:240],publication=False,native_acceptance="not_established")
        selected={pin:{"path":targets[pin]["path"],"owner":targets[pin]["owner"]} for pin in attestations}
        if selected:
            payload=dict(reader=working_reader,targets=selected,model=model,excluded=sorted(excluded))
            worker=Path(__file__).resolve();Require(worker.is_relative_to(scope["root"]),"depth worker checkout differs")
            process=subprocess.run([sys.executable,"-I","-B",str(worker),"worker"],input=json.dumps(payload,allow_nan=False).encode(),capture_output=True,timeout=120)
            Require(process.returncode==0,"working depth worker failed: "+process.stderr.decode(errors="replace")[-400:])
            projected=json.loads(process.stdout);Require(set(projected)==set(selected),"working depth roster differs")
            for pin,item in projected.items():
                if item["status"]=="typed_candidate":
                    Require(item["source"]==pin and item["owner"]==selected[pin]["owner"],"working hole result differs")
                    item.update(status="provisional",build_attestation=attestations[pin],proof_sha256=proof_pin,model_sha256=trained["sha256"])
            held.update(projected)
        Require(ReadBytes(proof_path)==proof_raw and Read(manifest_path)==manifest and Read(model_path)==trained,"depth proof changed during projection")
        Owner.Check(profile,prepared,scope)
        return dict(status="complete",targets=held,proof_sha256=proof_pin,model_sha256=trained["sha256"],publication=False,native_acceptance="not_established")
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],targets={},publication=False,native_acceptance="not_established")

if __name__=="__main__":
    if sys.argv[1:]!=["worker"]:raise SystemExit("unknown depth projection worker")
    payload=json.load(sys.stdin);print(json.dumps(Worker(payload["reader"],payload["targets"],payload["model"],set(payload["excluded"])),allow_nan=False))
