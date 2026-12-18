# SPDX-License-Identifier: MIT
"""Combine independently replayed hole fields into a bounded research model."""
import json
import math
import sqlite3
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from BlindBuildAttestation import Attest
import HoleDepthOwner as DepthOwner
import HoleTerminationOwner as TerminationOwner
import HoleSupportOwner as SupportOwner
from OperationFields import ReadBytes,Require
from QualifiedHoleDepth import Project as ProjectDepth
from QualifiedHoleTermination import Project as ProjectTermination
from QualifiedHoleSupport import Project as ProjectSupport
from SketchHoleProfile import Learn as LearnProfile,FreezeCandidate

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,sqlite3.Error,subprocess.SubprocessError)


def _Model(pin,owner,build,diameter,depth,termination):
    Require(diameter.get("status")=="provisional" and diameter.get("source")==pin and diameter.get("build")==build
            and diameter.get("publication") is False and diameter.get("native_acceptance")=="not_established","diameter profile unavailable")
    fields=diameter["fields"];Require(fields.get("feature")==owner and fields.get("shape")==["moSketchHole","circle"],"diameter owner differs")
    value=fields.get("diameter_mm");Require(type(value) in (int,float) and math.isfinite(value) and value>0 and fields.get("provenance"),"diameter evidence invalid")
    Require(termination.get("status")=="provisional" and termination.get("source")==pin and termination.get("owner")==owner
            and termination.get("termination") in ("blind","through_all") and termination.get("publication") is False
            and termination.get("native_acceptance")=="not_established","termination evidence unavailable")
    att=termination.get("build_attestation",{});Require(att.get("source")==pin and att.get("build")==build and att.get("evidence"),"termination build differs")
    result=dict(diameter=dict(status="provisional",value=value,unit="mm",editable=True,provenance=fields["provenance"],
                              program_sha256=diameter["program_sha256"],qualification="training_only"),
                termination=dict(status="provisional",value=termination["termination"],editable=True,
                                 provenance=termination["provenance"],proof_sha256=termination["proof_sha256"],
                                 program_sha256=termination["program_sha256"]))
    if termination["termination"]=="through_all":
        result["depth"]=dict(status="not_applicable",reason="blind depth does not define a through-all end")
    elif depth.get("status")!="provisional":
        result["depth"]=dict(status="held",reason=str(depth.get("reason","qualified depth unavailable"))[:240])
    else:
        Require(depth.get("source")==pin and depth.get("owner")==owner and depth.get("publication") is False
                and depth.get("native_acceptance")=="not_established","depth owner differs")
        att=depth.get("build_attestation",{});Require(att.get("source")==pin and att.get("build")==build and att.get("evidence"),"depth build differs")
        scalar=depth["fields"]["depth_m"];depth_value=scalar.get("value")
        Require(scalar.get("unit")=="m" and type(depth_value) in (int,float) and math.isfinite(depth_value) and depth_value>0,"depth scalar invalid")
        result["depth"]=dict(status="provisional",value=depth_value,unit="m",editable=True,provenance=scalar,proof_sha256=depth["proof_sha256"],model_sha256=depth["model_sha256"])
    return dict(status="research_model",source=pin,owner=owner,build=build,fields=result,
                support_status="unverified",writeback="not_established",publication=False,native_acceptance="not_established")


def _BindSupport(model,pin,owner,sketch_owner,build,support):
    if support.get("status")!="provisional":
        model["fields"]["support"]=dict(status="held",reason=str(support.get("reason","qualified support unavailable"))[:240])
        return model
    att=support.get("build_attestation",{});graph=support.get("graph",{});frame=graph.get("frame",{})
    Require(support.get("source")==pin and support.get("publication") is False and support.get("native_acceptance")=="not_established"
            and att.get("source")==pin and att.get("build")==build and att.get("evidence")
            and graph.get("status")=="qualified_graph_candidate" and graph.get("hole")==owner
            and isinstance(sketch_owner,str) and graph.get("owner")==sketch_owner and isinstance(graph.get("support_owner"),str) and graph["support_owner"]
            and graph.get("face_occurrence_status")=="not_established","qualified support owner differs")
    Require(all(isinstance(frame.get(k),list) and len(frame[k])==3 and all(type(v) in (int,float) and math.isfinite(v) for v in frame[k])
                for k in ("origin","x_axis","y_axis","normal","center_world_mm")),"qualified support frame invalid")
    Require(all(isinstance(support.get(k),str) and len(support[k])==64 and all(c in '0123456789abcdef' for c in support[k])
                for k in ("proof_sha256","graph_sha256")),"qualified support proof missing")
    model["fields"]["support"]=dict(status="provisional",frame=frame,sketch_owner=graph["owner"],support_owner=graph["support_owner"],
                                    proof_sha256=support["proof_sha256"],graph_sha256=support["graph_sha256"],
                                    face_occurrence_status="not_established")
    model["support_status"]="provisional"
    return model


def Build(depth_profile,depth_prepared,termination_profile,termination_prepared,sources,working_reader,targets,support_profile=None,support_prepared=None):
    try:
        Require(isinstance(targets,dict) and isinstance(sources,list) and sources and len(set(sources))==len(sources)
                and set(targets)<=set(sources),"working hole roster invalid")
        Require((depth_profile is None)==(depth_prepared is None),"partial depth qualification scope")
        tp=termination_prepared["plan"];ts=TerminationOwner.Scope(termination_profile,termination_prepared)
        TerminationOwner.Check(termination_profile,termination_prepared,ts)
        termination=ProjectTermination(termination_profile,termination_prepared,sources,working_reader,targets)
        Require(termination.get("status")=="complete" and set(termination["targets"])==set(targets),"qualified termination projection unavailable")
        ds=None;depth=dict(targets={pin:dict(status="held",reason="qualified blind depth unavailable") for pin in targets},proof_sha256=None)
        if depth_prepared is not None:
            dp=depth_prepared["plan"]
            Require(dp["baseline"]==tp["baseline"] and dp["build"]==tp["build"] and dp["source_revision"]==tp["source_revision"],"hole qualification scopes differ")
            ds=DepthOwner.Scope(depth_profile,depth_prepared);DepthOwner.Check(depth_profile,depth_prepared,ds)
            Require(ds["root"]==ts["root"] and ds["store"]==ts["store"],"hole owner sources differ")
            depth=ProjectDepth(depth_profile,depth_prepared,working_reader,targets)
            Require(depth.get("status")=="complete" and set(depth["targets"])==set(targets),"qualified depth projection unavailable")
        Require((support_profile is None)==(support_prepared is None),"partial support qualification scope")
        ss=None;support=dict(targets={pin:dict(status="held",reason="qualified support unavailable") for pin in targets},proof_sha256=None)
        if support_prepared is not None:
            sp=support_prepared["plan"]
            Require(sp["baseline"]==tp["baseline"] and sp["build"]==tp["build"] and sp["source_revision"]==tp["source_revision"],"hole support qualification scope differs")
            ss=SupportOwner.Scope(support_profile,support_prepared);SupportOwner.Check(support_profile,support_prepared,ss)
            Require(ss["root"]==ts["root"] and ss["store"]==ts["store"],"hole support owner source differs")
            support_targets={pin:{k:v for k,v in target.items() if k in ("path","owner_evidence")} for pin,target in targets.items()}
            replay=ProjectSupport(support_profile,support_prepared,working_reader,support_targets)
            if replay.get("status")=="complete":
                Require(set(replay["targets"])==set(targets),"support projection roster differs");support=replay
            else:
                Require(replay.get("status")=="held","unexpected support projection result")
                support["targets"]={pin:dict(status="held",reason=str(replay.get("reason","support unavailable"))[:240]) for pin in targets}
        training=LearnProfile(ts["store"],tp["baseline"],tp["build"]);frozen=FreezeCandidate(training)
        selected={};attestations={};held={}
        for pin,target in targets.items():
            try:
                Require(isinstance(target,dict) and set(target)<={"path","owner","owner_evidence"} and {"path","owner"}<=set(target),"invalid hole model target")
                att=Attest(target["path"],pin,ts["store"],tp["baseline"],target.get("owner_evidence",()))
                Require(att["source"]==pin and att["build"]==tp["build"] and att.get("evidence"),"diameter build unavailable")
                selected[pin]=dict(path=target["path"],build=tp["build"]);attestations[pin]=att
            except ERRORS as error:held[pin]=dict(status="held",reason=str(error)[:240],publication=False,native_acceptance="not_established")
        profiles={}
        if selected:
            entry=ts["root"]/"re/automation/InferenceGrid/Authoring/Independent/RunSketchProjection.py"
            Require(entry.resolve(strict=True)==entry and entry.is_file(),"pinned sketch projection entrypoint missing")
            process=subprocess.run([sys.executable,"-I","-B",str(entry),"hole_profile"],input=json.dumps([frozen,selected,working_reader],allow_nan=False).encode(),capture_output=True,timeout=120)
            Require(process.returncode==0,"working profile worker failed: "+process.stderr.decode(errors="replace")[-400:])
            profiles=json.loads(process.stdout);Require(set(profiles)==set(selected),"diameter projection roster differs")
        for pin,item in profiles.items():
            try:
                Require(item.get("program_sha256")==frozen["sha256"] and sha256(ReadBytes(Path(selected[pin]["path"]))).hexdigest()==pin,"diameter projection changed")
                model=_Model(pin,targets[pin]["owner"],tp["build"],item,depth["targets"][pin],termination["targets"][pin])
                model=_BindSupport(model,pin,targets[pin]["owner"],item["fields"]["owner"],tp["build"],support["targets"][pin])
                model["build_attestation"]=attestations[pin];held[pin]=model
            except ERRORS as error:held[pin]=dict(status="held",reason=str(error)[:240],publication=False,native_acceptance="not_established")
        if ds is not None:DepthOwner.Check(depth_profile,depth_prepared,ds)
        if ss is not None:SupportOwner.Check(support_profile,support_prepared,ss)
        TerminationOwner.Check(termination_profile,termination_prepared,ts)
        return dict(status="complete",targets=held,diameter_program_sha256=frozen["sha256"],
                    depth_proof_sha256=depth["proof_sha256"],termination_proof_sha256=termination["proof_sha256"],support_proof_sha256=support["proof_sha256"],
                    publication=False,native_acceptance="not_established")
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],targets={},publication=False,native_acceptance="not_established")
