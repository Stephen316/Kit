# SPDX-License-Identifier: MIT
"""Compare retained sketch length drivers to their native owner measurements."""
import math
import sqlite3
import struct
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from BlindBuildAttestation import Attest
from MeasuredSource import FrozenSource, Measured
from OperationFields import ReadBytes, Require
from Records import digest
from VerifyRules import CheckFrozen


def Project(path, source_pin, store_path, baseline, build):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    path = Path(path).absolute()
    raw = ReadBytes(path)
    Require(sha256(raw).hexdigest() == source_pin, "working source changed")
    store = Path(store_path).absolute()
    Require(store.resolve(strict=True) == store, "redirected exposure store")
    attestation = Attest(path,source_pin,store,baseline)
    Require(attestation["build"] == build, "working source build differs")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
        record,row,case,sample=FrozenSource(SimpleNamespace(source=path,baseline=baseline),db)
        Require(case["case"]["recipe"] in ("P03","P04") and sample["raw"] == raw
                and sample["source"] == source_pin and sample["build"] == build, "unsupported retained source")
        doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
        streams=SldprtArchive.from_bytes(raw).streams
        parameters={p.id:p for p in doc.parameters}
        Require(len(parameters)==len(doc.parameters), "duplicate decoded parameter identity")
        owners=[]
        holds=[]
        for sketch in doc.sketches:
            native=[f for f in sample["native"]["feature_tree"] if f["name"]==sketch.name and f["type"]=="ProfileFeature"]
            if not native:
                continue
            Require(len(native)==1 and sum(other.name==sketch.name for other in doc.sketches)==1
                    and not any(native[0][k] for k in ("suppressed","error_code","warning")), "ambiguous native sketch owner")
            fields=[]
            for parameter_id in sketch.parameter_ids:
                parameter=parameters[parameter_id]
                attrs=parameter.attributes
                state=attrs.get("native_role")
                if attrs.get("native_unit")!="m" or state not in ("native","unresolved"):
                    continue
                matches=[d for d in native[0]["dimensions"] if d["name"]==parameter.name]
                if not matches:
                    holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="native dimension missing"))
                    continue
                Require(len(matches)==1, "ambiguous native sketch dimension")
                measurement=matches[0]
                if measurement["driven_state"] != 2:
                    continue
                if state == "native":
                    Require(parameter.provenance is not None, "missing sketch scalar provenance")
                    value=attrs.get("native_value")
                    spans=[s for s in parameter.provenance.spans if s.record_kind=="dimension-scalar" and s.length==8]
                    Require(len(spans)==1, "ambiguous sketch scalar provenance")
                    stream,offset=spans[0].stream,spans[0].offset
                else:
                    Require(sketch.provenance is not None, "missing sketch owner provenance")
                    spans=[s for s in sketch.provenance.spans if s.record_kind=="sketch-record"
                           and s.stream=="Contents/Config-0-ResolvedFeatures"]
                    Require(len(spans)==1, "ambiguous unresolved sketch owner span")
                    span=spans[0]
                    data=streams[span.stream]
                    Require(0<=span.offset<span.offset+span.length<=len(data), "invalid sketch owner span")
                    candidates=[v for v in ParseScalars(data,ParseNames(data)) if v.name==parameter.name
                                and v.role=="native" and v.object_id is not None
                                and span.offset<v.name_offset<v.value_offset<=span.offset+span.length-8]
                    if len(candidates)!=1:
                        holds.append(dict(owner=sketch.id,parameter=parameter.id,reason="unresolved owner scalar ambiguous"))
                        continue
                    scalar=candidates[0]
                    value,stream,offset=scalar.value,span.stream,scalar.value_offset
                expected=measurement["system_value"]
                Require(type(value) in (int,float) and type(expected) in (int,float)
                        and math.isfinite(value) and math.isfinite(expected)
                        and math.isclose(value,expected,rel_tol=1e-11,abs_tol=1e-13), "native sketch dimension mismatch")
                Require(stream in streams and 0<=offset<=len(streams[stream])-8
                        and struct.unpack_from("<d",streams[stream],offset)[0]==value,
                        "sketch scalar bytes changed")
                fields.append(dict(parameter=parameter.id,name=parameter.name,field="length",unit="m",value=value,
                                   stream=stream,offset=offset,reader_state=state,native_dimension=digest(measurement)))
            if fields:
                owners.append(dict(owner=sketch.id,owner_name=sketch.name,fields=fields))
        Require(owners, "no native-matched sketch length drivers")
        current,saved=Measured(row,source_pin,sample["checkpoint"])
        Require(current["tokens"]==case["tokens"] and saved==sample and ReadBytes(path)==raw,
                "working source evidence changed")
        CheckFrozen(record)
        Require(db.execute("PRAGMA data_version").fetchone()==version, "exposure changed during comparison")
        return dict(status="native_fields_match",source=source_pin,build=build,checkpoint=sample["checkpoint"],
                    native=digest(sample["native"]),owners=owners,holds=holds,publication=False,
                    native_acceptance="not_established")


def ProjectBatch(targets, store_path, baseline, build):
    Require(isinstance(targets,dict), "working targets must map source pins to paths")
    results={}
    for pin,path in sorted(targets.items()):
        try:
            results[pin]=Project(path,pin,store_path,baseline,build)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error) as error:
            results[pin]=dict(status="held",source=pin,reason=str(error)[:240],publication=False,
                              native_acceptance="not_established")
    return dict(status="comparison_only",results=results,publication=False)
