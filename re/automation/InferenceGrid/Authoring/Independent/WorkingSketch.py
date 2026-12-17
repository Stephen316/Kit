# SPDX-License-Identifier: MIT
"""Attest each input before transferring a training-only sketch candidate."""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from OperationFields import ReadBytes, Require


def SketchTargets(inputs,timelines,spec,snapshot):
    from BlindBuildAttestation import OwnerSource
    from WorkingReports import MatchReports
    targets={}
    held={}
    profiles={}
    for key in ("extrusion_owner","cut_owner","blind_owner","radius_owner","midplane_owner"):
        profile=spec.get(key) or {}
        if profile.get("config") and profile.get("sha256"):
            profiles[(profile["config"],profile["sha256"])]=profile
    for pin,binding in inputs.items():
        try:
            path=Path(binding["path"])
            raw=ReadBytes(path)
            Require(sha256(raw).hexdigest()==pin,"working input changed")
            evidence=[]
            native=timelines.get(pin,{})
            if native.get("status")=="measured_subset":
                Require(native["source"]==pin and native["baseline"]==spec["baseline"],"different retained source")
                evidence.append(dict(provenance="retained",build=native["build"],checkpoint=native["checkpoint"],
                                     native=native["native"],source=pin))
            for profile in profiles.values():
                for claim in MatchReports(profile,snapshot,[pin])[pin]:
                    matched=OwnerSource(pin,raw,claim)
                    if matched:
                        evidence.append(matched)
            Require(evidence,"no native build receipt for working sketch")
            Require({e["build"] for e in evidence}=={spec["build"]},"incompatible sketch build evidence")
            Require(ReadBytes(path)==raw,"working sketch changed during build lookup")
            targets[pin]=dict(path=str(path),build=spec["build"],evidence=evidence)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError) as exc:
            held[pin]=dict(status="held",reason=str(exc)[:240],publication=False)
    return targets,held


def Transfer(kind,spec,targets,held):
    if kind=="hole_profile":
        from SketchHoleProfile import Learn,FreezeCandidate
    elif kind=="revolve_rectangle":
        from SketchRevolveConstruction import Learn,FreezeCandidate
    elif kind=="feature_rectangles":
        from SketchFeatureRectangles import Learn,FreezeCandidate
    elif kind=="rectangle_geometry":
        from SketchRectangleGeometry import Learn,FreezeCandidate
    elif kind=="circle_geometry":
        from SketchCircleGeometry import Learn,FreezeCandidate
    elif kind=="circle":
        from SketchCircleDiameter import Learn
        from SketchCircleProjection import FreezeCandidate
    else:
        from SketchLengthTransfer import Learn
        from SketchLengthProjection import FreezeCandidate
    result={}
    try:
        extra=(spec["working_reader"],) if kind=="revolve_rectangle" else ()
        result=Learn(Path(spec["store"])/"Exposure.sqlite3",spec["baseline"],spec["build"],*extra)
        frozen=FreezeCandidate(result)
        result["program"]=frozen
        result["targets"]=dict(held)
        if targets:
            proc=subprocess.run([sys.executable,"-I","-B",Path(__file__).with_name("RunSketchProjection.py"),kind],
                input=json.dumps([frozen,targets,spec["working_reader"]]).encode(),
                capture_output=True,timeout=120)
            Require(proc.returncode==0,proc.stderr.decode(errors="replace")[-400:])
            projected=json.loads(proc.stdout)
            Require(projected.keys()==targets.keys(),"missing working sketch receipt")
            for pin,item in projected.items():
                target=targets[pin]
                if item["status"]=="provisional":
                    Require(item["source"]==pin and item["build"]==target["build"] and
                            item["program_sha256"]==frozen["sha256"] and
                            sha256(ReadBytes(Path(target["path"]))).hexdigest()==pin,"working sketch projection changed")
                    Require(target["evidence"] and all(e["source"]==pin and e["build"]==item["build"]
                            and e["provenance"] in ("owner_report","retained") and e["checkpoint"] and e["native"]
                            for e in target["evidence"]),"missing matching native build evidence")
                    item["build_basis"]="source_attestation"
                    item["build_evidence"]=target["evidence"]
            if kind=="hole_profile":
                from SketchHoleFrame import ProjectExact
                paths={pin:targets[pin]["path"] for pin,item in projected.items() if item["status"]=="provisional"}
                try:
                    frames=ProjectExact(Path(spec["store"])/"Exposure.sqlite3",spec["baseline"],spec["build"],spec["working_reader"],paths)
                    for pin,frame in frames["targets"].items():
                        projected[pin]["exact_frame"]=frame
                except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError) as exc:
                    result["frame_hold"]=str(exc)[:240]
            result["targets"].update(projected)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError) as exc:
        result.update(status="held",reason=str(exc)[:240],publication=False)
    return result

def Rectangles(spec,verified,transfer):
    targets={pin:verified[pin] for pin,r in transfer.get("targets",{}).items()
             if r.get("status")=="provisional" and len(r["fields"])==2}
    if not targets:
        return
    geometry=Transfer("rectangle_geometry",spec,targets,{})
    transfer["geometry"]=geometry
    for pin,result in geometry.get("targets",{}).items():
        if result.get("status")!="provisional":
            continue
        scalars=transfer["targets"][pin]["fields"]
        shape=result["fields"]
        expected={(f["owner"],f["parameter"],f["value"],f["stream"],f["offset"]) for f in scalars}
        actual={(shape["owner"],f["parameter"],f["value_m"],f["stream"],f["offset"]) for f in shape["fields"]}
        if len(expected)!=2 or expected!=actual:
            geometry["targets"][pin]=dict(status="held",reason="rectangle owner or dimension mismatch")
