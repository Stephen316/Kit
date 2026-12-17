# SPDX-License-Identifier: MIT
"""Apply training-only typed sketch bindings without native receipt access."""
import math
import struct
import sys
from hashlib import sha256
from pathlib import Path

from OperationFields import ReadBytes, Require
from Records import digest


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["models"])==training["frozen_candidates"], "invalid sketch training")
    rules=[]
    for item in training["transfer"]:
        model=item["model"]
        Require(model in training["models"] and model["status"]=="training_candidate"
                and model["field"]=="length" and model["unit"]=="m"
                and len(item["observations"])==2 and all(item["observations"]), "invalid training transfer")
        shape=model["shape"]
        Require(len(shape)==3 and shape[:2]==["ProfileFeature","length"] and isinstance(shape[2],str),
                "invalid typed sketch binding")
        streams=set(model["training_streams"])
        for cohort in item["observations"]:
            for observation in cohort:
                Require(observation["shape"]==shape, "transfer shape changed")
                streams.add(observation["stream"])
        rules.append(dict(shape=shape,streams=sorted(streams)))
    Require(rules and len({tuple(r["shape"]) for r in rules})==len(rules), "ambiguous sketch candidates")
    tokens={t for cohort in training["cohorts"].values() for case in cohort for t in case["tokens"]}
    program=dict(version=1,status="training_only",build=training["build"],baseline=training["baseline"],
                 training_sha256=digest(training),rules=rules,excluded_tokens=sorted(tokens),
                 publication=False,qualification="independent unexposed validation required")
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
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    Require(digest(program)==program_pin and program.get("version")==1 and program.get("status")=="training_only"
            and program.get("publication") is False, "invalid sketch program")
    Require(source_build==program["build"], "working source build differs or is unverified")
    raw=ReadBytes(Path(path).absolute())
    Require(sha256(raw).hexdigest()==source_pin, "working source changed")
    archive=SldprtArchive.from_bytes(raw)
    resolved=archive.streams["Contents/Config-0-ResolvedFeatures"]
    excluded=set(program["excluded_tokens"])
    Require("archive:"+source_pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,
            "working source overlaps training evidence")
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    parameters={p.id:p for p in doc.parameters}
    Require(len(parameters)==len(doc.parameters), "duplicate decoded parameter identity")
    found={tuple(rule["shape"]):[] for rule in program["rules"]}
    holds=[]
    blocked=set()
    for sketch in doc.sketches:
        owners=[o for o in doc.feature_timeline if o.sketch_id==sketch.id and o.attributes.get("native_type")=="Sketch"]
        if (len(owners)!=1 or owners[0].suppressed
                or owners[0].attributes.get("native_object_id")!=sketch.attributes.get("native_object_id")
                or getattr(owners[0].definition,"object_data",{}).get("native_class")!="moProfileFeature_c"):
            holds.append(dict(owner=sketch.id,reason="ambiguous sketch owner"))
            blocked.update(("ProfileFeature","length",parameters[p].name) for p in sketch.parameter_ids
                           if p in parameters and ("ProfileFeature","length",parameters[p].name) in found)
            continue
        for parameter_id in sketch.parameter_ids:
            parameter=parameters[parameter_id]
            shape=("ProfileFeature","length",parameter.name)
            if shape not in found:
                continue
            attrs=parameter.attributes
            if attrs.get("equation_source") or attrs.get("native_operands") or attrs.get("native_unit")!="m" or attrs.get("native_role") not in ("native","unresolved"):
                blocked.add(shape)
                holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="reference or unsupported scalar"))
                continue
            state=attrs["native_role"]
            if state=="native":
                spans=[s for s in (parameter.provenance.spans if parameter.provenance else ())
                       if s.record_kind=="dimension-scalar" and s.length==8]
                if len(spans)!=1:
                    blocked.add(shape)
                    holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="ambiguous scalar provenance"))
                    continue
                stream,offset,value=spans[0].stream,spans[0].offset,attrs.get("native_value")
            else:
                spans=[s for s in (sketch.provenance.spans if sketch.provenance else ())
                       if s.record_kind=="sketch-record" and s.stream=="Contents/Config-0-ResolvedFeatures"]
                if len(spans)!=1 or spans[0].stream not in archive.streams:
                    blocked.add(shape)
                    holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="ambiguous sketch span"))
                    continue
                span=spans[0];data=archive.streams[span.stream]
                Require(0<=span.offset<span.offset+span.length<=len(data), "invalid sketch span")
                candidates=[v for v in ParseScalars(data,ParseNames(data)) if v.name==parameter.name
                            and v.role=="native" and v.object_id is not None
                            and span.offset<v.name_offset<v.value_offset<=span.offset+span.length-8]
                if len(candidates)!=1:
                    blocked.add(shape)
                    holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="ambiguous owner scalar"))
                    continue
                stream,offset,value=span.stream,candidates[0].value_offset,candidates[0].value
            rule=next(r for r in program["rules"] if tuple(r["shape"])==shape)
            if stream not in rule["streams"]:
                blocked.add(shape)
                holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="unseen scalar stream"))
                continue
            Require(type(value) in (int,float) and math.isfinite(value) and stream in archive.streams
                    and 0<=offset<=len(archive.streams[stream])-8
                    and struct.unpack_from("<d",archive.streams[stream],offset)[0]==value, "working scalar bytes changed")
            found[shape].append(dict(owner=sketch.id,parameter=parameter.id,name=parameter.name,field="length",
                                     unit="m",value=value,stream=stream,offset=offset,reader_state=state,
                                     status="provisional",driver_status="unverified"))
    fields=[]
    for shape,items in found.items():
        if len(items)==1 and shape not in blocked:
            fields.append(items[0])
        else:
            holds.append(dict(shape=list(shape),reason="candidate absent or ambiguous"))
    Require(ReadBytes(Path(path).absolute())==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,
            "working source or reader manifest changed during projection")
    Worktree(root,reader["revision"])
    return dict(status="provisional" if fields else "held",source=source_pin,build=source_build,
                build_basis="caller_asserted",program_sha256=program_pin,fields=fields,holds=holds,
                publication=False,native_acceptance="not_established")
