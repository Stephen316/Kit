# SPDX-License-Identifier: MIT
"""Replay qualified hole support evidence and project bounded typed owner graphs."""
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
from ExtrusionDimensions import Dimensions
from HoleSupportCycle import State,Training,Qualification,Receipts
from HoleSupportLearning import ReadRoles,ROLES
import HoleSupportOwner as Owner
from OperationFields import ReadBytes,Require
from ProgressCapture import Worktree
from Records import digest
from SketchCircleGeometry import Close,Vector
from SketchHoleProfile import Typed


ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,sqlite3.Error,subprocess.SubprocessError)


def Graph(raw):
    from convert import open_document
    value=Typed(raw);doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    holes=[f for f in doc.feature_timeline if f.id==value["feature"]];Require(len(holes)==1,"typed hole owner ambiguous")
    hole=holes[0];attrs=hole.attributes
    Require(attrs.get("family_code")==458 and attrs.get("operation_code")==2 and attrs.get("schema_code") in (64,192)
            and attrs.get("termination_code") in (0,1) and not hole.suppressed,"typed hole operation outside support scope")
    bosses=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Extrusion"
            and f.attributes.get("native_object_id") in attrs.get("native_dependencies",())]
    Require(len(bosses)==1,"typed support boss ambiguous");boss=bosses[0];ba=boss.attributes
    Require(not boss.suppressed and boss.order<hole.order and ba.get("family_code")==320 and ba.get("operation_code")==0
            and ba.get("schema_code") in (64,192) and ba.get("termination_code")==0 and ba.get("direction_multiplier")==1
            and ba.get("start_condition") in (None,"sketch_plane"),"typed seed outside support scope")
    refs=attrs.get("native_selection_references",());Require(isinstance(refs,(list,tuple)) and refs
            and all(isinstance(r,(list,tuple)) and len(r)==2 and r[0]==ba.get("native_object_id") and type(r[1]) is int for r in refs),"typed face producer ambiguous")
    occurrences=sorted(r[1] for r in refs);Require(len(set(occurrences))==len(occurrences),"duplicate typed face references")
    seed=[s for s in doc.sketches if s.id==boss.sketch_id];Require(len(seed)==1,"typed seed profile ambiguous");seed=seed[0]
    profiles=[f for f in doc.feature_timeline if f.sketch_id==seed.id and f.attributes.get("native_type")=="Sketch"]
    Require(len(profiles)==1 and not profiles[0].suppressed and profiles[0].attributes.get("native_object_id")==seed.attributes.get("native_object_id"),"typed seed owner ambiguous")
    seed_lines=[e for e in seed.entities if not e.construction]
    Require(len(seed_lines)==4 and all(e.kind.value=="line" for e in seed_lines),"typed seed boundary unsupported")
    edges=[]
    for edge in seed_lines:
        a=[edge.geometry.start.x,edge.geometry.start.y];b=[edge.geometry.end.x,edge.geometry.end.y]
        Require(all(type(v) in (int,float) and math.isfinite(v) for v in a+b) and not Close(a,b),"invalid typed seed edge")
        edges.append(sorted([a,b]))
    seed_edges=sorted(edges);Require(len({json.dumps(edge) for edge in seed_edges})==4,"duplicate typed seed edges")
    planes=[p for p in doc.support_planes if p.id==seed.support_plane_id]
    Require(len(planes)==1 and planes[0].transform is not None and not planes[0].support_selection_id
            and seed.attributes.get("support_plane_source") in ("plane-reference","typed-archive-reference")
            and seed.attributes.get("support_plane_native_id")==planes[0].attributes.get("native_object_id"),"typed seed support ambiguous")
    target_sketch=[s for s in doc.sketches if s.id==value["owner"]];Require(len(target_sketch)==1,"typed hole profile missing")
    target_sketch=target_sketch[0]
    Require(target_sketch.attributes.get("support_plane_source")=="stream-order", "hole support already resolved or has different scope")
    tf=planes[0].transform;origin=Vector(tf.origin);x=Vector(tf.x_axis);y=Vector(tf.y_axis);normal=Vector(tf.z_axis)
    Require(all(all(type(v) in (int,float) and math.isfinite(v) for v in axis) for axis in (origin,x,y,normal))
            and all(math.isclose(sum(v*v for v in a),1,rel_tol=1e-10,abs_tol=1e-10) for a in (x,y,normal))
            and all(abs(sum(a*b for a,b in zip(u,v)))<=1e-10 for u,v in ((x,y),(x,normal),(y,normal))),"typed seed frame invalid")
    cross=[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];Require(Close(cross,normal),"typed seed frame is not right handed")
    scalars=Dimensions(raw,boss);Require(set(scalars)=={"seed_height_mm"},"seed depth scalar identity ambiguous")
    scalar=scalars["seed_height_mm"];depth=scalar["value"]*1000
    Require(math.isfinite(depth) and depth>0 and type(ba.get("length_mm")) in (int,float)
            and math.isclose(ba["length_mm"],depth,rel_tol=1e-10,abs_tol=1e-9),"typed seed depth differs")
    frame_origin=[origin[i]+normal[i]*depth for i in range(3)]
    center=[frame_origin[i]+value["center_local_mm"][0]*x[i]+value["center_local_mm"][1]*y[i] for i in range(3)]
    signature=dict(shape=["moSketchHole","boss_positive_cap"],seed_family=320,seed_schema=ba["schema_code"],
                   hole_family=458,hole_schema=attrs["schema_code"],hole_termination=attrs["termination_code"],
                   seed_edges=seed_edges,seed_origin=origin,circle_center=value["center_local_mm"],
                   face_occurrences=occurrences,depth_scalar="seed_height_mm",axes=dict(x_axis=x,y_axis=y,normal=normal))
    return dict(status="unqualified_graph",signature=signature,owner=value["owner"],hole=value["feature"],support_owner=boss.id,
                support_owner_native_id=ba["native_object_id"],frame=dict(origin=frame_origin,x_axis=x,y_axis=y,normal=normal,center_world_mm=center),
                circle=value["circle"],center_local_mm=value["center_local_mm"],radius_mm=value["radius_mm"],
                depth_mm=depth,depth_scalar=dict(name="seed_height_mm",**scalar),face_occurrence_status="not_established")


def Signatures(cases):
    values=[]
    for case in cases:
        for sample in case["samples"]:
            Require(sha256(sample["raw"]).hexdigest()==sample["source"],"graph source changed")
            values.append(Graph(sample["raw"])["signature"])
    Require(values,"qualified source graph is missing")
    unique=[]
    for value in values:
        if value not in unique:unique.append(value)
    return sorted(unique,key=lambda v:json.dumps(v,sort_keys=True))


def Worker(reader,targets,signatures,excluded):
    root=Path(reader["root"]).resolve(strict=True);Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json");Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    from convert.adapters.solidworks import SldprtArchive
    output={}
    for pin,path in targets.items():
        try:
            path=Path(path).absolute();raw=ReadBytes(path);Require(sha256(raw).hexdigest()==pin,"working source changed")
            resolved=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
            Require("archive:"+pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,"working source overlaps qualification controls")
            graph=Graph(raw);Require(graph["signature"] in signatures,"working hole graph outside qualified scope")
            Require(ReadBytes(path)==raw,"working source changed")
            output[pin]=dict(status="typed_candidate",source=pin,graph=graph,publication=False,native_acceptance="not_established")
        except ERRORS as exc:output[pin]=dict(status="held",reason=str(exc)[:240],publication=False,native_acceptance="not_established")
    Require(ReadBytes(root/"re/automation/Corpus.json")==manifest,"working reader manifest changed");Worktree(root,reader["revision"])
    return output


def Project(profile,prepared,working_reader,targets):
    try:
        scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope);used=State(profile,prepared,scope)
        Require(all(r in used and used[r][0]=="complete" for r in ROLES),"qualification controls incomplete")
        output=scope["output"]
        Require(all((output/name).is_file() for name in ("HoleSupportTrainingAttempt.json","HoleSupportTrainingExposure.json",
                "HoleSupportTrainingModel.json","HoleSupportValidationAttempt.json","HoleSupportQualification.json")),"qualification evidence incomplete")
        trained=Training(profile,prepared,scope,used)
        host=scope["settings"]["host_sha256"];frozen=trained["model"]["frozen"]
        training=ReadRoles(prepared["plan"],prepared["plan_sha256"],ROLES[:2],frozen["training_receipts"],host,scope["claims"])
        signatures=Signatures(training);signature_pin=digest(signatures)
        Require(all(signature["shape"]==frozen["model"]["shape"] and signature["axes"]==frozen["model"]["axes"] for signature in signatures),"trained graph differs from frozen support model")
        proof=Qualification(profile,prepared,scope,used,trained)
        Require(proof["status"]=="qualified_candidate" and proof["publication"] is False,"hole support model is not qualified")
        validation_receipts=Receipts(prepared,scope,used,ROLES[2:])
        validation=ReadRoles(prepared["plan"],prepared["plan_sha256"],ROLES[2:],validation_receipts,host,scope["claims"])
        Require(digest(signatures)==signature_pin and all(signature in signatures for signature in Signatures(validation)),"validation graph contradicts frozen graph")
        proof_path=Path(proof["proof_path"]);proof_raw=ReadBytes(proof_path)
        Require(sha256(proof_raw).hexdigest()==proof["proof_sha256"],"qualification proof changed")
        evidence=json.loads(proof_raw);Require(evidence["model_sha256"]==trained["model"]["sha256"],"qualification model changed")
        excluded=set(frozen["training_tokens"])|set(evidence["validation_tokens"]);attestations={};held={}
        for pin,target in targets.items():
            try:
                Require(isinstance(target,dict) and set(target)<={"path","owner_evidence"} and "path" in target,"invalid working source target")
                att=Attest(target["path"],pin,scope["store"],prepared["plan"]["baseline"],target.get("owner_evidence",()))
                Require(att["build"]==prepared["build"],"working source build differs from qualified model")
                attestations[pin]=att
            except ERRORS as exc:held[pin]=dict(status="held",reason=str(exc)[:240],publication=False,native_acceptance="not_established")
        selected={pin:targets[pin]["path"] for pin in attestations}
        if selected:
            payload=dict(reader=working_reader,targets=selected,signatures=signatures,excluded=sorted(excluded))
            process=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"worker"],input=json.dumps(payload,allow_nan=False).encode(),capture_output=True,timeout=120)
            Require(process.returncode==0,"working support worker failed: "+process.stderr.decode(errors="replace")[-400:])
            projected=json.loads(process.stdout);Require(set(projected)==set(selected),"working support roster differs")
            for pin,item in projected.items():
                if item["status"]=="typed_candidate":
                    item["status"]="provisional";item["graph"]["status"]="qualified_graph_candidate"
                    item.update(build_attestation=attestations[pin],proof_sha256=proof["proof_sha256"],graph_sha256=signature_pin)
            held.update(projected)
        Require(ReadBytes(proof_path)==proof_raw,"qualification proof changed")
        Owner.Check(profile,prepared,scope)
        return dict(status="complete",targets=held,proof_sha256=proof["proof_sha256"],graph_sha256=signature_pin,
                    publication=False,native_acceptance="not_established")
    except ERRORS as exc:
        return dict(status="held",reason=str(exc)[:300],targets={},publication=False,native_acceptance="not_established")


if __name__=="__main__":
    if sys.argv[1:]!=["worker"]:raise SystemExit("unknown qualified hole support worker")
    payload=json.load(sys.stdin);print(json.dumps(Worker(payload["reader"],payload["targets"],payload["signatures"],set(payload["excluded"])),allow_nan=False))
