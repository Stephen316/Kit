# SPDX-License-Identifier: MIT
"""Freeze and validate source-bound native hole support-depth controls."""
import json
import math
import sqlite3
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaseEvidence import ControlTokens, Observe
from OperationFields import Examples, ReadBytes, Require
from ProgressCapture import Read, ValidReport, Worktree
from Records import digest
from SketchCircleGeometry import Close, Vector
from SketchHoleProfile import Observe as ObserveHole
from SketchHoleFrame import Frame
from HoleFaceIdentityComparison import Compare as CompareFaceIdentity
from VerifyRules import CheckFrozen


ROLES=("training_a","training_b","validation_a","validation_b")


def FaceIdentityEvidence(case):
    payload=dict(schema=1,role=case["role"],case_sha256=case["source"],
                 claim_sha256=case["receipt"]["claim_sha256"],report_sha256=case["receipt"]["report_sha256"],
                 checkpoint=case["checkpoint"],sources=[sample["source"] for sample in case["samples"]],
                 comparison=CompareFaceIdentity(case,"RecipeProfile"))
    return dict(evidence=payload,sha256=digest(payload))


def Plan(plan,pin):
    Require(isinstance(plan,dict) and digest(plan)==pin and plan.get("schema")==1 and plan.get("mode")=="qualification"
            and plan.get("feature")=="family:holes:simple-hole" and plan.get("capture_authorized") is False,"qualification plan changed")
    rows=plan["cases"];Require([r["role"] for r in rows]==list(ROLES),"qualification roles changed")
    seen=set()
    for row in rows:
        case=row["case"]
        Require(case["recipe"]=="hole-support-qualification" and ValidateSolid(case)==case and digest(case)==row["case_sha256"]
                and set(ControlTokens(case))==set(row["tokens"]) and seen.isdisjoint(row["tokens"]),"qualification case or role changed")
        seen.update(row["tokens"])
    return {r["role"]:r for r in rows}


def Context(db,plan,capture_root):
    Worktree(str(Path(capture_root).resolve(strict=True)),plan["source_revision"])
    row=db.execute("SELECT payload FROM frozen WHERE identity=?",(plan["baseline"],)).fetchone()
    Require(row is not None,"unknown frozen registry");record=json.loads(row[0]);Require(digest(record)==plan["baseline"],"frozen registry changed");CheckFrozen(record)
    guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
    Require(sha256(snapshot).hexdigest()==plan["snapshot"]==record["pins"][str(guard.resolve())],"qualification snapshot changed")
    retained=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(retained));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(retained),"wrong retained reader")
    return record,guard,snapshot


def Receipt(plan,plan_pin,role,row,descriptor,host_pin,claim_directory,*,discriminator="hole-support"):
    from convert.adapters.solidworks import SldprtArchive
    folder=Path(descriptor["folder"]).absolute();Require(folder.resolve(strict=True)==folder,"redirected qualification folder")
    claim_dir=Path(claim_directory).absolute();Require(claim_dir.resolve(strict=True)==claim_dir,"redirected qualification claim directory")
    claim_path=claim_dir/(row["case_sha256"]+".json");claim=Read(claim_path,descriptor["claim_sha256"])
    request=claim["request"];case=row["case"]
    Require(Path(claim["folder"])==folder and claim["revision"]==plan["source_revision"] and claim["host_sha256"]==host_pin
            and claim["normalized"]==case and ValidateSolid(claim["case"])==case and request["case"]==claim["case"]
            and request["snapshot"]==plan["snapshot"] and request["discriminator"]==discriminator+":"+plan_pin+":"+role,
            "qualification owner claim differs")
    Require(Read(folder/"Admission.json")=={k:v for k,v in claim.items() if k!="folder"},"qualification admission differs")
    report_path=folder/"Report.json";report=Read(report_path,descriptor["report_sha256"]);ValidReport(report,folder,case)
    Require(report["measurements"]["configured_case"]==case,"qualification measured case changed")
    sources={a["file"]:ReadBytes(Path(a["path"])) for a in report["archives"]}
    Require(len(sources)==len(report["archives"]),"duplicate qualification archives")
    checkpoint=digest(report);samples=Examples(report["measurements"],sources,checkpoint,observer=Observe)
    Require(all(s["build"]==plan["build"] for s in samples),"native build differs")
    tokens=set(ControlTokens(case))|{"checkpoint:"+checkpoint,"source:"+digest([row["case_sha256"],checkpoint])}
    for sample in samples:
        tokens.add("archive:"+sample["source"])
        resolved=SldprtArchive.from_bytes(sample["raw"]).streams["Contents/Config-0-ResolvedFeatures"]
        tokens.add("resolved:"+sha256(resolved).hexdigest())
    Require(Read(claim_path,descriptor["claim_sha256"])==claim and Read(report_path,descriptor["report_sha256"])==report,"qualification receipt changed")
    result=dict(role=role,case=case,source=row["case_sha256"],checkpoint=checkpoint,tokens=sorted(tokens),samples=samples,
                receipt=dict(folder=str(folder),claim_sha256=descriptor["claim_sha256"],report_sha256=descriptor["report_sha256"]))
    if discriminator=="hole-support":
        result["face_identity_evidence"]=FaceIdentityEvidence(result)
    return result


def Observation(case,build):
    from convert import open_document
    observed=ObserveHole(case,build);result=[]
    for sample,local in zip(case["samples"],observed["observations"],strict=True):
        doc=open_document(sample["raw"],source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
        holes=[f for f in doc.feature_timeline if f.id==local["feature"]];Require(len(holes)==1,"typed hole changed")
        parents=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Extrusion" and f.attributes.get("native_object_id") in holes[0].attributes.get("native_dependencies",())]
        Require(len(parents)==1 and parents[0].attributes.get("family_code")==320 and parents[0].attributes.get("operation_code")==0
                and parents[0].attributes.get("termination_code")==0 and parents[0].attributes.get("direction_multiplier")==1,"unsupported typed seed boss")
        boss=parents[0];depth=boss.attributes.get("length_mm")
        Require(type(depth) in (int,float) and math.isfinite(depth) and depth>0,"typed seed depth missing")
        Require(case["case"]["recipe"]=="hole-support-qualification" and
                math.isclose(depth,case["case"]["options"]["seed_height_mm"],rel_tol=1e-10,abs_tol=1e-9),"native seed depth differs from frozen case")
        seed_sketch=[s for s in doc.sketches if s.id==boss.sketch_id];Require(len(seed_sketch)==1,"typed seed sketch missing")
        seed=seed_sketch[0];planes=[p for p in doc.support_planes if p.id==seed.support_plane_id]
        Require(len(planes)==1 and planes[0].transform is not None and not planes[0].support_selection_id
                and seed.attributes.get("support_plane_native_id")==planes[0].attributes.get("native_object_id"),"typed seed frame ambiguous")
        tf=planes[0].transform;origin=Vector(tf.origin);x=Vector(tf.x_axis);y=Vector(tf.y_axis);normal=Vector(tf.z_axis)
        Require(all(all(type(v) in (int,float) and math.isfinite(v) for v in axis) for axis in (origin,x,y,normal)),"typed seed frame invalid")
        native=sample["native"];native_boss=[f for f in native["feature_tree"] if f["type"]=="Extrusion" and f["name"]==boss.name]
        Require(len(native_boss)==1 and not any(native_boss[0][k] for k in ("suppressed","error_code","warning")),"native seed boss ambiguous")
        dims=[d for d in native_boss[0]["dimensions"] if d["name"]=="seed_height_mm"]
        Require(len(dims)==1 and dims[0]["driven_state"]==2 and math.isclose(dims[0]["system_value"]*1000,depth,rel_tol=1e-10,abs_tol=1e-9),"native seed depth differs")
        native_sketch=[s for s in native["sketches"] if s["name"]==local["owner_name"]];Require(len(native_sketch)==1,"native hole sketch missing")
        receipt=native_sketch[0].get("support_face_owner")
        Require(isinstance(receipt,dict) and receipt.get("status")=="measured" and receipt.get("support_type")==2
                and receipt.get("feature_name")==boss.name and receipt.get("feature_type")=="Extrusion","native support owner receipt missing or contradictory")
        frame=Frame(native_sketch[0],local);expected=[origin[i]+normal[i]*depth for i in range(3)]
        Require(Close(frame["origin"],expected) and all(Close(a,b) for a,b in zip((frame["x_axis"],frame["y_axis"],frame["normal"]),(x,y,normal),strict=True)),"native support frame contradicts seed cap")
        result.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],depth_mm=depth,seed_owner=boss.id,
                           hole_owner=local["owner"],frame=frame,shape=["moSketchHole","boss_positive_cap"],
                           axes=dict(x_axis=x,y_axis=y,normal=normal),support_owner_native_name=boss.name))
    return result


def Fit(observations,build):
    Require(observations and len({o["depth_mm"] for o in observations})>=2
            and len({tuple(o["shape"]) for o in observations})==1,"training lacks distinct seed depths")
    axes=observations[0]["axes"];Require(all(o["axes"]==axes for o in observations),"training support orientations differ")
    return dict(shape=observations[0]["shape"],axes=axes,relation="seed_positive_end_cap",build=build,status="training_candidate")


def Exposure(db):
    return {r[0] for r in db.execute("SELECT DISTINCT token FROM exposure")}


def ReadRoles(plan,plan_pin,roles,receipts,host_pin,claim_directory):
    rows=Plan(plan,plan_pin);Require(set(receipts)==set(roles),"qualification receipt roles differ")
    cases=[Receipt(plan,plan_pin,role,rows[role],receipts[role],host_pin,claim_directory) for role in roles]
    seen=set()
    for case in cases:
        Require(seen.isdisjoint(case["tokens"]),"qualification actual evidence overlaps");seen.update(case["tokens"])
    return cases


def TrainingLedger(descriptor,plan_pin,receipts):
    Require(isinstance(descriptor,dict) and set(descriptor)=={"path","sha256"},"invalid training ledger pin")
    path=Path(descriptor["path"]).absolute();ledger=Read(path,descriptor["sha256"])
    Require(isinstance(ledger,dict) and set(ledger)=={"plan_sha256","reports","tokens"}
            and ledger["plan_sha256"]==plan_pin and ledger["reports"]=={role:receipts[role]["report_sha256"] for role in ROLES[:2]}
            and isinstance(ledger["tokens"],list) and len(ledger["tokens"])==len(set(ledger["tokens"]))
            and all(isinstance(t,str) for t in ledger["tokens"]),"training exposure ledger differs")
    return ledger


def PrepareTrainingLedger(plan,plan_pin,training_receipts,host_pin,capture_root,claim_directory,store_path):
    rows=Plan(plan,plan_pin);store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();record,guard,snapshot=Context(db,plan,capture_root)
        exposed=Exposure(db);reserved=set().union(*(set(rows[r]["tokens"]) for r in ROLES[2:]))
        Require(reserved.isdisjoint(exposed),"validation cases exposed")
        cases=ReadRoles(plan,plan_pin,ROLES[:2],training_receipts,host_pin,claim_directory)
        actual=set().union(*(set(c["tokens"]) for c in cases));Require(actual.isdisjoint(reserved),"training overlaps validation")
        payload=dict(plan_sha256=plan_pin,reports={role:training_receipts[role]["report_sha256"] for role in ROLES[:2]},tokens=sorted(actual))
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"qualification evidence changed")
        return dict(ledger=payload,sha256=digest(payload),capture_authorized=False)


def FreezeTraining(plan,plan_pin,training_receipts,host_pin,capture_root,claim_directory,store_path,training_ledger):
    rows=Plan(plan,plan_pin);store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();record,guard,snapshot=Context(db,plan,capture_root);ledger=TrainingLedger(training_ledger,plan_pin,training_receipts);exposed=Exposure(db)|set(ledger["tokens"])
        reserved=set().union(*(set(rows[r]["tokens"]) for r in ROLES[2:]));Require(reserved.isdisjoint(exposed),"validation cases exposed")
        cases=ReadRoles(plan,plan_pin,ROLES[:2],training_receipts,host_pin,claim_directory)
        actual=set().union(*(set(c["tokens"]) for c in cases));Require(actual==set(ledger["tokens"]) and actual<=exposed and actual.isdisjoint(reserved),"training evidence not durably exposed or overlaps validation")
        observations=[o for c in cases for o in Observation(c,plan["build"])];model=Fit(observations,plan["build"])
        frozen=dict(schema=1,plan_sha256=plan_pin,model=model,training_receipts=training_receipts,
                    training_tokens=sorted(actual),training_ledger=training_ledger,training_observations=observations,host_sha256=host_pin,
                    capture_root=str(Path(capture_root).resolve()),claim_directory=str(Path(claim_directory).absolute()),publication=False)
        CheckFrozen(record);Require(TrainingLedger(training_ledger,plan_pin,training_receipts)==ledger and ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"qualification evidence changed")
        return dict(frozen=frozen,sha256=digest(frozen))


def Validate(plan,plan_pin,frozen,model_pin,validation_receipts,host_pin,capture_root,claim_directory,store_path,training_ledger):
    rows=Plan(plan,plan_pin);Require(digest(frozen)==model_pin and frozen.get("plan_sha256")==plan_pin and frozen.get("publication") is False
        and frozen.get("host_sha256")==host_pin and frozen.get("capture_root")==str(Path(capture_root).resolve())
        and frozen.get("claim_directory")==str(Path(claim_directory).absolute()) and frozen.get("training_ledger")==training_ledger,"training model or owner changed")
    store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();record,guard,snapshot=Context(db,plan,capture_root);ledger=TrainingLedger(training_ledger,plan_pin,frozen["training_receipts"]);exposed=Exposure(db)|set(ledger["tokens"])
        training=ReadRoles(plan,plan_pin,ROLES[:2],frozen["training_receipts"],host_pin,claim_directory)
        actual=set().union(*(set(c["tokens"]) for c in training));Require(actual==set(frozen["training_tokens"])==set(ledger["tokens"]) and actual<=exposed,"training exposure changed")
        Require(set().union(*(set(rows[r]["tokens"]) for r in ROLES[2:])).isdisjoint(exposed),"validation cases exposed")
        validation=ReadRoles(plan,plan_pin,ROLES[2:],validation_receipts,host_pin,claim_directory)
        valid=set().union(*(set(c["tokens"]) for c in validation));Require(valid.isdisjoint(exposed) and valid.isdisjoint(actual),"validation actual evidence exposed")
        training_obs=[o for c in training for o in Observation(c,plan["build"])];Require(training_obs==frozen["training_observations"],"training observations changed")
        observations=[o for c in validation for o in Observation(c,plan["build"])];model=frozen["model"]
        Require(model==Fit(training_obs,plan["build"]),"frozen model differs from training evidence")
        Require(model.get("status")=="training_candidate" and model.get("relation")=="seed_positive_end_cap" and model.get("build")==plan["build"]
                and all(o["shape"]==model["shape"] and o["axes"]==model["axes"] for o in observations),"validation contradicts frozen candidate")
        Require({o["depth_mm"] for o in observations}.isdisjoint({o["depth_mm"] for o in training_obs}) and len({o["depth_mm"] for o in observations})>=2,"validation depths are not independent")
        CheckFrozen(record);Require(TrainingLedger(training_ledger,plan_pin,frozen["training_receipts"])==ledger and ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"qualification evidence changed")
        return dict(status="qualified_candidate",plan_sha256=plan_pin,model_sha256=model_pin,model=model,validation_observations=observations,
                    validation_tokens=sorted(valid),publication=False,native_acceptance="not_established")
