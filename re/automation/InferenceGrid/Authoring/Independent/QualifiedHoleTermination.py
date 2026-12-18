# SPDX-License-Identifier: MIT
"""Replay qualified hole termination evidence and project build-attested sources."""
import json
import sqlite3
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

here=Path(__file__).resolve().parent
if __name__=="__main__":sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]

from BlindBuildAttestation import Attest
from HoleTerminationCycle import State
import HoleTerminationOwner as Owner
from HoleTerminationTransfer import FreezeCandidate,Worker
from OperationFields import ReadBytes,Require
from ProgressCapture import Read
from Records import digest

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,sqlite3.Error,subprocess.SubprocessError)


def Project(profile,prepared,sources,working_reader,targets):
    try:
        Require(isinstance(targets,dict) and isinstance(sources,list) and sources and len(set(sources))==len(sources)
                and all(Owner.Pin(s) for s in sources) and set(targets)<=set(sources),"invalid termination working roster")
        scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope);used=State(profile,prepared,scope,sources)
        Require(all(role in used and used[role][0]=="complete" for role in Owner.ROLES),"termination validation controls incomplete")
        output=scope["output"];manifest_path=output/"HoleTerminationPrepared.json";Owner.CheckFile(manifest_path)
        manifest=Read(manifest_path);Require(manifest==dict(prepared=prepared,sources=sources),"termination frozen manifest differs")
        proof_path=output/"HoleTerminationQualification.json";Owner.CheckFile(proof_path)
        evidence=Owner.Evidence(profile,prepared,sources);Require(Read(proof_path)==evidence,"termination qualification proof changed")
        proof=evidence["proof"];training=prepared["training"];frozen=FreezeCandidate(training)
        Require(evidence.get("capture_authorized") is False and digest(proof)==evidence.get("sha256")
                and proof.get("status")=="qualified_candidate" and proof.get("plan_sha256")==prepared["plan_sha256"]
                and proof.get("program_sha256")==prepared["plan"]["program_sha256"]==frozen["sha256"]
                and proof.get("model")==frozen["program"]["model"] and proof.get("publication") is False
                and proof.get("native_acceptance")=="not_established" and frozen["program"]["build"]==prepared["build"],"termination proof is not qualified")
        proof_raw=ReadBytes(proof_path);proof_pin=sha256(proof_raw).hexdigest()
        program=dict(frozen["program"]);program["excluded_tokens"]=sorted(set(program["excluded_tokens"])|set(proof["validation_tokens"]))
        attested={};held={}
        for pin,target in targets.items():
            try:
                Require(Owner.Pin(pin) and isinstance(target,dict) and set(target)<={"path","owner","owner_evidence"}
                        and {"path","owner"}<=set(target) and isinstance(target["owner"],str) and target["owner"],"invalid termination target")
                att=Attest(target["path"],pin,scope["store"],prepared["plan"]["baseline"],target.get("owner_evidence",()))
                Require(att["build"]==prepared["build"],"source build differs from qualified termination model")
                attested[pin]=att
            except ERRORS as error:held[pin]=dict(status="held",reason=str(error)[:240],publication=False,native_acceptance="not_established")
        selected={pin:{"path":targets[pin]["path"],"owner":targets[pin]["owner"]} for pin in attested}
        if selected:
            worker=Path(__file__).resolve();Require(worker.is_relative_to(scope["root"]),"termination worker checkout differs")
            payload=dict(reader=working_reader,targets=selected,program=program)
            process=subprocess.run([sys.executable,"-I","-B",str(worker),"worker"],input=json.dumps(payload,allow_nan=False).encode(),capture_output=True,timeout=120)
            Require(process.returncode==0,"working termination worker failed: "+process.stderr.decode(errors="replace")[-400:])
            projected=json.loads(process.stdout);Require(set(projected)==set(selected),"termination working roster differs")
            for pin,row in projected.items():
                if row.get("status")=="typed_candidate":
                    Require(row.get("source")==pin and row.get("owner")==selected[pin]["owner"] and row.get("termination") in ("blind","through_all"),"termination projection scope differs")
                    row.update(status="provisional",build_attestation=attested[pin],proof_sha256=proof_pin,program_sha256=frozen["sha256"])
                else:Require(row.get("status")=="held","unexpected termination target result")
            held.update(projected)
        Require(ReadBytes(proof_path)==proof_raw and Read(manifest_path)==manifest,"termination proof changed during projection")
        Owner.Check(profile,prepared,scope)
        return dict(status="complete",targets=held,proof_sha256=proof_pin,program_sha256=frozen["sha256"],publication=False,native_acceptance="not_established")
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],targets={},publication=False,native_acceptance="not_established")

if __name__=="__main__":
    if sys.argv[1:]!=["worker"]:raise SystemExit("unknown qualified termination worker")
    payload=json.load(sys.stdin);print(json.dumps(Worker(payload["reader"],payload["targets"],payload["program"]),allow_nan=False))
