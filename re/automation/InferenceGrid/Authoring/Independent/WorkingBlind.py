# SPDX-License-Identifier: MIT
"""Drive a single frozen blind-depth experiment through its bounded stages."""
from pathlib import Path
from hashlib import sha256
import sqlite3
import subprocess
from BlindCycle import Run
from ProgressCapture import Read
from ReplayRetained import SourceKey
from OperationFields import Require


def ApplyAttested(spec,batch,registry,profile,prepared,row,targets):
    from BlindBuildAttestation import ReadAttested
    from BlindQualifiedReader import Qualify
    from WorkingReports import MatchReports
    directory=Path(profile["directory"]).resolve(strict=True)
    model=directory/"TrainingModel.json"
    cycle=directory/"Qualification.json"
    proof=directory/"BlindQualified.json"
    model_pin=sha256(model.read_bytes()).hexdigest()
    cycle_pin=sha256(cycle.read_bytes()).hexdigest()
    if profile["capture_budget"]:
        qualified=Qualify(profile,prepared,row,registry,model_pin,cycle_pin)
        proof_pin=qualified["sha256"]
    else:
        Require(proof.exists(),"no existing provisional blind proof")
        proof_pin=sha256(proof.read_bytes()).hexdigest()
    results={}
    for pin,path in sorted(targets.items()):
        try:
            matched=MatchReports(profile,prepared["snapshot"],{pin:path})
            Require(isinstance(matched,dict) and set(matched).issubset({pin})
                    and isinstance(matched.get(pin,[]),list),"invalid working report matches")
            evidence=list(spec.get("blind_source_evidence",[])) + matched.get(pin,[])
            output=ReadAttested(profile,prepared,row,registry,spec["baseline"],model_pin,cycle_pin,proof_pin,
                                {pin:path},evidence)
            owners=output["targets"].get(pin,[])
            results[pin]=dict(status="provisional" if owners else "held",proof_sha256=proof_pin,
                              reason="attested owner match" if owners else "no qualified owner match",
                              build_attestation=output["build_attestations"][pin],owners=owners)
            for item in batch["extrusions"]["targets"].get(pin,[]):
                matches=[v for v in owners if v["owner"]==item.get("owner")]
                if len(matches)==1:
                    item["blind_candidate"]=dict(matches[0],proof_sha256=proof_pin,
                                                  build_attestation=output["build_attestations"][pin])
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,sqlite3.Error,subprocess.SubprocessError) as exc:
            results[pin]=dict(status="held",reason=str(exc)[:240])
    batch["extrusions"]["blind"]["qualified_reader"]=dict(status="provisional",sources=results,
                                                           publication="provisional")


def ProcessBlind(spec,batch,registry,working_root=None):
    if working_root is not None:
        Require(Path(working_root).resolve(strict=True)==Path(spec["working_reader"]["root"]).resolve(strict=True), "different working SDK")
    blind=batch["extrusions"]["blind"]
    pair=blind.get("next_pair",{})
    if pair.get("status")!="prepared":
        return
    profile=spec.get("blind_owner",{"capture_budget":0})
    prepared=pair["owner_requests"]
    try:
        frozen=Read(Path(pair["path"]),pair["sha256"])
        Require(prepared["freeze"]==frozen["freeze_sha256"],"different blind control freeze")
        row=None
        cached=bool(profile.get("directory") and (Path(profile["directory"])/"Qualification.json").exists())
        if profile["capture_budget"] or cached:
            from QualifiedRead import Candidates
            config=Path(profile["config"]).resolve(strict=True)
            Read(config,profile["sha256"])
            state=Read(config.parent/"Status.json",prepared["snapshot"])
            groups,_,_=Candidates(state,None)
            row,=[r for group in groups.values() for r in group if r[2]["case"]["recipe"]=="P03"
                  and list(SourceKey(r))==frozen["source"]]
        targets={f["source"]:f["working_path"] for e in batch["experiments"].values()
                 for f in e.get("findings",[]) if "working_path" in f}
        stages=[]
        for _ in range(4):
            result=Run(profile,prepared,row,registry,targets)
            if result["status"]!="progress":
                blind["cycle"]=dict({k:v for k,v in result.items() if k!="targets"},stages=stages)
                if result["status"]=="qualified_candidate" or cached:
                    try:
                        ApplyAttested(spec,batch,registry,profile,prepared,row,targets)
                    except (ValueError,TypeError,KeyError,OSError,RuntimeError,sqlite3.Error,subprocess.SubprocessError) as exc:
                        blind["qualified_reader"]=dict(status="held",reason=str(exc)[:240])
                return
            Require(result["stage"] not in stages,"unchanged blind experiment stage")
            stages.append(result["stage"])
        raise ValueError("blind experiment exhausted its four-stage limit")
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,sqlite3.Error,subprocess.SubprocessError) as exc:
        blind["cycle"]=dict(status="held",reason=str(exc)[:240])
