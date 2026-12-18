# SPDX-License-Identifier: MIT
"""Learn blind versus through-all hole endings from independently reopened controls."""
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path

here=Path(__file__).resolve().parent
if __name__=="__main__":sys.path[:0]=[str(here),str(here.parent),str(here.parents[2])]

from OperationFields import ReadBytes,Require
from Records import digest
from ReplayRetained import Candidates,SourceKey
from SketchHoleProfile import Observe as ObserveProfile,Typed as TypedProfile
from SketchLengthTransfer import Preflight
from VerifyRules import CheckFrozen


def Typed(raw):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import DecodeNative
    import math
    value=TypedProfile(raw)
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    owners=[step for step in doc.feature_timeline if step.id==value["feature"]]
    Require(len(owners)==1 and not owners[0].suppressed,"typed hole owner ambiguous")
    owner=owners[0];attrs=owner.attributes
    Require(attrs.get("native_type")=="Cut" and attrs.get("family_code")==458 and attrs.get("operation_code")==2
            and type(attrs.get("schema_code")) is int and type(attrs.get("termination_code")) is int,"unsupported typed hole operation")
    streams=SldprtArchive.from_bytes(raw).streams
    model=DecodeNative(streams["swXmlContents/KeyWords"],streams["Contents/Config-0-ResolvedFeatures"])
    features=[item for item in model.features if item.object_id==attrs["native_object_id"]]
    Require(len(features)==1 and features[0].kind=="Cut" and features[0].name==owner.name,
            "ambiguous native sketch hole dimensions")
    dimensions=features[0].dimensions
    Require(len(dimensions)<=1,"unsupported compound hole dimensions")
    if dimensions:
        depth=dimensions[0]
        Require(depth.kind=="depth" and depth.name=="D1" and type(depth.value_mm) in (float,int)
                and math.isfinite(depth.value_mm) and depth.value_mm>0
                and type(attrs.get("length_mm")) in (float,int) and math.isfinite(attrs["length_mm"]) and attrs["length_mm"]>0,
                "inconsistent hole depth roster")
    else:
        Require(attrs.get("length_mm") is None,"unresolved hole depth roster")
    spans=[dict(stream=s.stream,offset=s.offset,length=s.length,record_kind=s.record_kind) for s in (owner.provenance.spans if owner.provenance else ())]
    Require(spans and all(s["stream"]=="Contents/Config-0-ResolvedFeatures" and s["length"]>0 for s in spans),"missing typed hole owner provenance")
    return dict(owner=owner.id,owner_name=owner.name,signature=dict(native_type=attrs["native_type"],family=attrs["family_code"],
                schema=attrs["schema_code"],operation=attrs["operation_code"],dimension_kinds=[d.kind for d in dimensions]),provenance=spans)


def Observe(case,build):
    ObserveProfile(case,build)
    rows=[]
    for sample in case["samples"]:
        raw=sample["raw"];Require(sha256(raw).hexdigest()==sample["source"] and sample["build"]==build,"hole source or build differs")
        typed=Typed(raw);matches=[f for f in sample["native"]["feature_tree"] if f["name"]==typed["owner_name"] and f["type"]=="SketchHole"]
        Require(len(matches)==1 and not any(matches[0][k] for k in ("suppressed","error_code","warning")),"native hole owner differs")
        op=matches[0]["operation"]
        Require(isinstance(op,dict) and op.get("kind")=="simple_hole" and type(op.get("type")) is int and op["type"] in (0,1)
                and op.get("reverse_direction") is False and op.get("draft") is False,"unsupported native hole ending")
        rows.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],native_type=op["type"],**typed))
    Require({row["native_type"] for row in rows}=={0,1},"control lacks native blind and through-all variants")
    return dict(source=case["source"],tokens=case["tokens"],observations=rows)


def Fit(cases,build):
    rules={}
    for case in cases:
        for row in case["observations"]:
            key=json.dumps(row["signature"],sort_keys=True,separators=(',',':'))
            previous=rules.setdefault(key,row["native_type"])
            Require(previous==row["native_type"],"typed hole signature contradicts native end condition")
    Require(set(rules.values())=={0,1},"training lacks both native end conditions")
    return dict(build=build,rules=[dict(signature=json.loads(k),native_type=v) for k,v in sorted(rules.items())],
                status="training_candidate")


def Check(model,cases):
    for case in cases:
        for row in case["observations"]:
            matches=[rule for rule in model["rules"] if rule["signature"]==row["signature"]]
            Require(len(matches)==1 and matches[0]["native_type"]==row["native_type"],"held training control contradicts hole termination")


def Learn(store_path,baseline,build,forbidden=()):
    Require(isinstance(build,str) and build and all(isinstance(t,str) for t in forbidden),"invalid learning scope")
    store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();frozen=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(frozen is not None,"unknown frozen registry");record=json.loads(frozen[0]);Require(digest(record)==baseline,"changed frozen registry");CheckFrozen(record)
        reader=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(reader));import convert
        Require(Path(convert.__file__).resolve().is_relative_to(reader),"wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None)
        rows=sorted((r for g in groups.values() for r in g if r[2]["case"]["recipe"]=="hole-simple"),key=lambda r:tuple(SourceKey(r)))
        allowed=frozenset(r[0] for r in db.execute("select token from exposure group by token having min(owner)='training' and max(owner)='training'"))
        seen=set(forbidden);cache={};selected=[];attempted=set()
        for row in rows:
            identity=tuple(SourceKey(row))
            if identity in attempted:continue
            attempted.add(identity)
            try:
                case=Preflight(db,row,checkpoint_index=cache,training=allowed)
                if not seen.isdisjoint(case["tokens"]):continue
                observed=Observe(case,build)
            except (ValueError,TypeError,KeyError,OSError) as exc:
                if 'native' in str(exc).lower():raise RuntimeError('native hole termination counterexample: '+str(exc)[:160]) from exc
                continue
            seen.update(case["tokens"]);selected.append(observed)
            if len(selected)==4:break
        Require(len(selected)==4,"insufficient disjoint training-owned hole ending controls")
        model=Fit(selected[:2],build);pin=digest(model);Check(model,selected[2:]);Require(digest(model)==pin,"training model changed")
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"native roster changed")
        return dict(status="training_only",baseline=baseline,build=build,model=model,model_sha256=pin,
                    training=selected[:2],challenge=selected[2:],forbidden_tokens=sorted(set(forbidden)),excluded_tokens=sorted(seen),
                    qualification="independent unexposed validation required",publication=False,native_acceptance="not_established")


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["model"])==training["model_sha256"] and len(training["training"])==len(training["challenge"])==2,
            "invalid hole termination training")
    Check(training["model"],training["training"]+training["challenge"])
    program=dict(version=1,status="training_only",build=training["build"],baseline=training["baseline"],model=training["model"],
                 training_sha256=digest(training),excluded_tokens=training["excluded_tokens"],publication=False,
                 qualification="independent unexposed validation required")
    return dict(program=program,sha256=digest(program))


def PrepareValidation(training,exposed,claimed,source_revision,snapshot):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from CaseEvidence import ControlTokens
    frozen=FreezeCandidate(training)
    Require(isinstance(source_revision,str) and len(source_revision)==40 and all(c in '0123456789abcdef' for c in source_revision),"invalid source revision")
    Require(isinstance(snapshot,str) and len(snapshot)==64 and all(c in '0123456789abcdef' for c in snapshot),"invalid guard snapshot")
    Require(all(isinstance(t,str) for t in exposed) and all(isinstance(t,str) for t in claimed),"invalid exposure or claims")
    forbidden=set(exposed)|set(claimed)|set(training["excluded_tokens"]);cases=[]
    for role in ("validation_a","validation_b"):
        selected=None
        for diameter in (4.23,4.57,5.13,5.61,6.31,6.89,7.37,7.83):
            case=ValidateSolid(dict(recipe="hole-simple",parameters=dict(diameter_mm=diameter),options={}))
            Require(ValidateSolid(case)==case and any(v["name"]=="through-all" for v in case["options"]["program"]["variants"]),"hole termination variation changed")
            tokens=set(ControlTokens(case))
            if forbidden.isdisjoint(tokens):
                selected=dict(role=role,case=case,case_sha256=digest(case),tokens=sorted(tokens));break
        Require(selected is not None,"independent hole termination controls overlap exposure or claims")
        forbidden.update(selected["tokens"]);cases.append(selected)
    plan=dict(schema=1,mode="qualification",feature="family:holes:simple-hole",source_revision=source_revision,
              snapshot=snapshot,baseline=training["baseline"],build=training["build"],training_sha256=digest(training),
              program_sha256=frozen["sha256"],cases=cases,capture_authorized=False)
    pin=digest(plan);ReplayValidation(plan,pin,training)
    return dict(plan=plan,sha256=pin)


def ReplayValidation(plan,pin,training):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from CaseEvidence import ControlTokens
    frozen=FreezeCandidate(training)
    Require(isinstance(plan,dict) and digest(plan)==pin and plan.get("schema")==1 and plan.get("mode")=="qualification"
            and plan.get("feature")=="family:holes:simple-hole" and plan.get("capture_authorized") is False
            and plan.get("training_sha256")==digest(training) and plan.get("program_sha256")==frozen["sha256"]
            and plan.get("baseline")==training["baseline"] and plan.get("build")==training["build"],"hole termination validation plan differs")
    revision=plan.get("source_revision");snapshot=plan.get("snapshot")
    Require(isinstance(revision,str) and len(revision)==40 and all(c in '0123456789abcdef' for c in revision)
            and isinstance(snapshot,str) and len(snapshot)==64 and all(c in '0123456789abcdef' for c in snapshot),"hole termination source pin differs")
    cases=plan["cases"];Require([r["role"] for r in cases]==["validation_a","validation_b"],"hole termination roles differ")
    seen=set(training["excluded_tokens"])
    for row in cases:
        case=row["case"];Require(case.get("recipe")=="hole-simple" and ValidateSolid(case)==case and digest(case)==row["case_sha256"]
            and row["tokens"]==sorted(ControlTokens(case)) and any(v["name"]=="through-all" for v in case["options"]["program"]["variants"]),"hole validation case changed")
        Require(seen.isdisjoint(row["tokens"]),"hole validation overlaps training or reserved evidence");seen.update(row["tokens"])
    return dict(status="prepared",plan_sha256=pin,capture_authorized=False,cases=cases)


ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,AttributeError,sqlite3.Error,subprocess.SubprocessError)

def Worker(reader,targets,program):
    from ProgressCapture import Worktree
    root=Path(reader["root"]).resolve(strict=True);Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json");Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    from convert.adapters.solidworks import SldprtArchive
    output={};excluded=set(program["excluded_tokens"])
    for pin,target in targets.items():
        try:
            path=Path(target["path"]).absolute();raw=ReadBytes(path);Require(sha256(raw).hexdigest()==pin,"working source changed")
            resolved=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
            Require("archive:"+pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,"source overlaps training or reserved evidence")
            value=Typed(raw);Require(value["owner"]==target["owner"],"working hole owner differs")
            rules=[r for r in program["model"]["rules"] if r["signature"]==value["signature"]]
            Require(len(rules)==1 and rules[0]["native_type"] in (0,1),"hole signature outside training scope")
            Require(ReadBytes(path)==raw,"working source changed")
            output[pin]=dict(status="typed_candidate",source=pin,owner=value["owner"],signature=value["signature"],provenance=value["provenance"],
                termination="blind" if rules[0]["native_type"]==0 else "through_all",publication=False,native_acceptance="not_established")
        except ERRORS as error:output[pin]=dict(status="held",reason=str(error)[:240],publication=False,native_acceptance="not_established")
    Require(ReadBytes(root/"re/automation/Corpus.json")==manifest,"working reader manifest changed");Worktree(root,reader["revision"])
    return output


def Project(store_path,baseline,build,training,working_reader,targets):
    from BlindBuildAttestation import Attest
    try:
        Require(Learn(store_path,baseline,build,training["forbidden_tokens"])==training,"hole termination evidence changed")
        frozen=FreezeCandidate(training);program=frozen["program"]
        Require(program["baseline"]==baseline and program["build"]==build and isinstance(targets,dict),"projection scope differs")
        attested={};held={}
        for pin,target in targets.items():
            try:
                Require(isinstance(pin,str) and len(pin)==64 and all(c in '0123456789abcdef' for c in pin),"invalid source pin")
                Require(isinstance(target,dict) and set(target)<={"path","owner","owner_evidence"} and {"path","owner"}<=set(target)
                        and isinstance(target["owner"],str) and target["owner"],"invalid hole target")
                att=Attest(target["path"],pin,store_path,baseline,target.get("owner_evidence",()))
                Require(att["build"]==build,"source build differs from training")
                attested[pin]=att
            except ERRORS as error:held[pin]=dict(status="held",reason=str(error)[:240],publication=False,native_acceptance="not_established")
        selected={pin:{"path":targets[pin]["path"],"owner":targets[pin]["owner"]} for pin in attested}
        if selected:
            payload=dict(reader=working_reader,targets=selected,program=program)
            process=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"worker"],input=json.dumps(payload,allow_nan=False).encode(),capture_output=True,timeout=120)
            Require(process.returncode==0,"working termination worker failed: "+process.stderr.decode(errors="replace")[-400:])
            projected=json.loads(process.stdout);Require(set(projected)==set(selected),"working hole roster differs")
            for pin,row in projected.items():
                if row["status"]=="typed_candidate":row.update(status="provisional",build_attestation=attested[pin],program_sha256=frozen["sha256"])
            held.update(projected)
        return dict(status="complete",targets=held,program=frozen,publication=False,native_acceptance="not_established")
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],targets={},publication=False,native_acceptance="not_established")

if __name__=="__main__":
    if sys.argv[1:]!=["worker"]:raise SystemExit("unknown hole termination worker")
    payload=json.load(sys.stdin);print(json.dumps(Worker(payload["reader"],payload["targets"],payload["program"]),allow_nan=False))
