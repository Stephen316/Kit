# SPDX-License-Identifier: MIT
"""Project a frozen training-only circle candidate onto raw working parts."""
import math
import struct
import sys
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path

from OperationFields import ReadBytes, Require
from Records import digest


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["candidate"])==training["frozen_candidate"]
            and not training["counterexamples"], "invalid circle training")
    candidate=training["candidate"]
    shape=candidate["shape"]
    Require(candidate["status"]=="training_candidate" and candidate["field"]=="diameter_m"
            and candidate["unit"]=="m" and len(shape)==4
            and shape[:3]==["moProfileFeature_c","circle","diameter"] and isinstance(shape[3],str)
            and len(training["training"])==len(training["challenge"])==2,
            "unsupported circle training candidate")
    streams=set(candidate["training_streams"])
    tokens=set()
    for role in ("training","challenge"):
        for case in training[role]:
            Require(case["observations"] and tokens.isdisjoint(case["tokens"]), "overlapping circle evidence")
            tokens.update(case["tokens"])
            for observation in case["observations"]:
                Require(observation["shape"]==shape, "circle challenge shape differs")
                streams.add(observation["stream"])
    program=dict(version=1,status="training_only",build=training["build"],baseline=training["baseline"],
                 training_sha256=digest(training),shape=shape,streams=sorted(streams),
                 excluded_tokens=sorted(tokens),publication=False,
                 qualification="independent unexposed validation required")
    return dict(program=program,sha256=digest(program))


def Project(path, source_pin, program, program_pin, source_build, reader):
    from ProgressCapture import Worktree
    root=Path(reader["root"]).resolve(strict=True)
    Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json")
    Require(sha256(manifest).hexdigest()==reader["manifest_sha256"], "working reader manifest changed")
    sys.path.insert(0,str(root/"src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"), "wrong working reader")
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    Require(digest(program)==program_pin and program.get("version")==1 and program.get("status")=="training_only"
            and program.get("publication") is False, "invalid circle program")
    Require(isinstance(program.get("shape"),list) and len(program["shape"])==4
            and program["shape"][:3]==["moProfileFeature_c","circle","diameter"]
            and isinstance(program["shape"][3],str) and isinstance(program.get("streams"),list),
            "unsupported circle program")
    Require(isinstance(source_build,str) and bool(source_build) and source_build==program["build"],
            "working source build differs or is unverified")
    path=Path(path).absolute()
    raw=ReadBytes(path)
    Require(sha256(raw).hexdigest()==source_pin, "working source changed")
    archive=SldprtArchive.from_bytes(raw)
    resolved=archive.streams["Contents/Config-0-ResolvedFeatures"]
    excluded=set(program["excluded_tokens"])
    Require("archive:"+source_pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,
            "working source overlaps training evidence")
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    parameters={p.id:p for p in doc.parameters}
    Require(len(parameters)==len(doc.parameters), "duplicate decoded parameter identity")
    fields=[];holds=[]
    for sketch in doc.sketches:
        owners=[o for o in doc.feature_timeline if o.sketch_id==sketch.id and o.attributes.get("native_type")=="Sketch"]
        circles=[e for e in sketch.entities if e.kind.value=="circle" and not e.construction]
        if not circles:
            continue
        if (len(owners)!=1 or owners[0].suppressed or owners[0].attributes.get("native_object_id")!=sketch.attributes.get("native_object_id")
                or getattr(owners[0].definition,"object_data",{}).get("native_class")!=program["shape"][0]
                or len(circles)!=1 or len([e for e in sketch.entities if not e.construction])!=1
                or len(sketch.parameter_ids)!=1):
            holds.append(dict(owner=sketch.id,reason="ambiguous circle owner or profile"))
            continue
        parameter=parameters[sketch.parameter_ids[0]];attrs=parameter.attributes
        if (parameter.name!=program["shape"][3] or attrs.get("dimension_kind")!="diameter"
                or attrs.get("native_role")!="driving" or attrs.get("native_unit")!="m" or attrs.get("equation_source")):
            holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="unsupported or reference diameter"))
            continue
        operands=attrs.get("native_operands") or ()
        if (len(operands)!=1 or not isinstance(operands[0],Mapping) or operands[0].get("entity_index") is None
                or operands[0].get("entity_index")!=circles[0].attributes.get("profile_index")):
            holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="diameter operand is absent or ambiguous"))
            continue
        owner_spans=[s for s in (sketch.provenance.spans if sketch.provenance else ()) if s.record_kind=="circular-sketch"]
        scalar_spans=[s for s in (parameter.provenance.spans if parameter.provenance else ())
                      if s.record_kind=="sketch-diameter-scalar" and s.length==8]
        if len(owner_spans)!=1 or len(scalar_spans)!=1:
            holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="ambiguous diameter provenance"))
            continue
        owner,scalar=owner_spans[0],scalar_spans[0]
        if (owner.stream!=scalar.stream or owner.stream not in program["streams"] or owner.stream not in archive.streams
                or not 0<=owner.offset<owner.offset+owner.length<=len(archive.streams[owner.stream])
                or not owner.offset<=scalar.offset<=owner.offset+owner.length-8
                or not owner.offset<=operands[0].get("offset",-1)<owner.offset+owner.length):
            holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="diameter span or stream differs"))
            continue
        value=attrs.get("native_value");radius=circles[0].geometry.radius
        Require(type(value) in (int,float) and math.isfinite(value) and value>0
                and type(radius) in (int,float) and math.isfinite(radius) and radius>0
                and math.isclose(value,radius*0.002,rel_tol=1e-11,abs_tol=1e-13)
                and struct.unpack_from("<d",archive.streams[scalar.stream],scalar.offset)[0]==value,
                "working diameter scalar differs")
        fields.append(dict(owner=sketch.id,parameter=parameter.id,name=parameter.name,field="diameter_m",unit="m",
                           value=value,stream=scalar.stream,offset=scalar.offset,status="provisional"))
    if len(fields)!=1 or holds:
        if len(fields)>1:holds.append(dict(reason="multiple matching circle owners"))
        if not fields and not holds:holds.append(dict(reason="no matching typed circle owner"))
        fields=[]
    Require(ReadBytes(path)==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,
            "working source or reader manifest changed")
    Worktree(root,reader["revision"])
    return dict(status="provisional" if fields else "held",source=source_pin,build=source_build,
                build_basis="caller_asserted",program_sha256=program_pin,fields=fields,holds=holds,
                publication=False,native_acceptance="not_established")
