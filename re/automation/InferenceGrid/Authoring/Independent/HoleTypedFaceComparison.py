# SPDX-License-Identifier: MIT
"""Compare source-owned support references with sealed native face receipts."""
import sqlite3
import subprocess
from hashlib import sha256
from pathlib import Path

from HoleFaceIdentityComparison import _selection
from HoleSupportCycle import State,Training,Qualification,Receipts
from HoleSupportLearning import ReadRoles,ROLES
from HoleTypedSupport import CompareNative
import HoleSupportOwner as Owner
from OperationFields import ReadBytes,Require

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,sqlite3.Error,subprocess.SubprocessError)


def Compare(sample,build):
    try:
        matched=CompareNative(sample,build);typed=matched["typed"]
        owner,token,tokens,index=_selection(sample,typed["sketch_name"])
        Require(owner==(typed["producer_name"],"Extrusion"),"native face owner differs from typed support")
        sketches=[s for s in sample["native"]["sketches"] if s["name"]==typed["sketch_name"]];Require(len(sketches)==1,"native sketch ambiguous")
        face=sketches[0]["support_face_identity"];selected=face.get("selected_numeric_identity");candidate=face["faces"][index].get("numeric_identity")
        Require(isinstance(selected,dict) and selected.get("status")=="observed" and selected==candidate
                and type(selected.get("face_id")) is int and type(selected.get("feature_id")) is int,"numeric native face identity unavailable")
        numbers=[]
        for item in face["faces"]:
            identity=item.get("numeric_identity")
            Require(isinstance(identity,dict) and identity.get("status")=="observed" and type(identity.get("face_id")) is int,"native face id roster unavailable")
            numbers.append(identity["face_id"])
        Require(numbers.count(selected["face_id"])==1,"native face numeric identity ambiguous")
        occurrence=typed["native_reference"]["occurrence"]
        return dict(status="observed",source=sample["source"],checkpoint=sample["checkpoint"],build=build,
                    hole=typed["hole"],sketch=typed["sketch"],producer=typed["producer"],typed_reference=typed["native_reference"],
                    typed_spans=typed["spans"],native_selected_index=index,native_face_id=selected["face_id"],
                    native_feature_id=selected["feature_id"],native_reference_sha256=sha256(token.encode("ascii")).hexdigest(),
                    numeric_values_equal=(selected["face_id"]==occurrence),native_to_archive_correspondence="not_established",
                    publication=False,native_acceptance="not_established")
    except ERRORS as error:
        return dict(status="held",source=sample.get("source") if isinstance(sample,dict) else None,
                    reason=str(error)[:240],native_to_archive_correspondence="not_established",publication=False,native_acceptance="not_established")


def Collect(profile,prepared):
    try:
        scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope);used=State(profile,prepared,scope)
        Require(all(role in used and used[role][0]=="complete" for role in ROLES),"support qualification controls incomplete")
        output=scope["output"]
        Require(all((output/name).is_file() for name in ("HoleSupportTrainingAttempt.json","HoleSupportTrainingExposure.json",
                "HoleSupportTrainingModel.json","HoleSupportValidationAttempt.json","HoleSupportQualification.json")),"support qualification evidence incomplete")
        trained=Training(profile,prepared,scope,used);proof=Qualification(profile,prepared,scope,used,trained)
        Require(proof.get("status")=="qualified_candidate" and proof.get("publication") is False,"support qualification unavailable")
        proof_path=Path(proof["proof_path"]);proof_raw=ReadBytes(proof_path)
        Require(sha256(proof_raw).hexdigest()==proof["proof_sha256"],"support proof changed")
        host=scope["settings"]["host_sha256"];roles={};bindings={}
        for role in ROLES:
            descriptors=Receipts(prepared,scope,used,(role,))
            case,=ReadRoles(prepared["plan"],prepared["plan_sha256"],(role,),descriptors,host,scope["claims"])
            roles[role]=dict(receipt=descriptors[role],samples=[Compare(sample,prepared["build"]) for sample in case["samples"]])
            bindings[role]=dict(tokens=case["tokens"],samples=[(s["source"],s["checkpoint"]) for s in case["samples"]])
        Require(Qualification(profile,prepared,scope,used,trained)==proof,"support qualification changed during comparison")
        for role in ROLES:
            case,=ReadRoles(prepared["plan"],prepared["plan_sha256"],(role,),Receipts(prepared,scope,used,(role,)),host,scope["claims"])
            Require(bindings[role]==dict(tokens=case["tokens"],samples=[(s["source"],s["checkpoint"]) for s in case["samples"]]),"support source evidence changed")
        Require(Qualification(profile,prepared,scope,used,trained)==proof,"support qualification changed after source replay")
        Require(ReadBytes(proof_path)==proof_raw,"support proof changed during comparison")
        Owner.Check(profile,prepared,scope);Require(State(profile,prepared,scope)==used,"support claims changed during comparison")
        return dict(status="complete",plan_sha256=prepared["plan_sha256"],support_proof_sha256=proof["proof_sha256"],roles=roles,
                    native_to_archive_correspondence="not_established",publication=False,native_acceptance="not_established")
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],native_to_archive_correspondence="not_established",publication=False,native_acceptance="not_established")
