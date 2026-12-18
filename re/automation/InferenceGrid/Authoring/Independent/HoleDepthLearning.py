# SPDX-License-Identifier: MIT
"""Learn the source-owned blind depth from edited and independently reopened holes."""
from contextlib import closing
from hashlib import sha256
import math
from pathlib import Path
import sqlite3

from HoleDepthChallenge import Replay
from HoleSupportLearning import Context, Exposure, Receipt, ROLES
from OperationFields import OwnerInputs, Fit, Verify, Require, ReadBytes
from Records import digest
from VerifyRules import CheckFrozen


def Inputs(raw):
    from convert import open_document
    from interchange.history import HoleFeature
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,
                      include_brep=False,include_tessellation=False)
    owner,=[f for f in doc.feature_timeline if not f.suppressed and f.attributes.get("native_type")=="Cut"
            and (isinstance(f.definition,HoleFeature) or getattr(f.definition,"object_data",{}).get("native_class")=="moSketchHole")]
    Require(owner.sketch_id and len(doc.sketches)==2,"unsupported hole profile")
    row=OwnerInputs(raw,doc,owner,False)
    from SketchHoleDepthSpec import Extract
    from struct import error as StructError
    try:
        ending=Extract(raw,owner.attributes["native_object_id"])
    except StructError as exc:
        raise ValueError("invalid typed hole depth framing") from exc
    Require(ending["termination"]=="blind" and ending["owner_name"]==owner.name
            and ending["profile_id"]==owner.attributes["profile_native_id"],"no matching blind hole depth owner")
    proof=ending["depth_provenance"]
    name=proof["parameter_name"]
    Require(isinstance(name,str) and name and proof["unit"]=="m","unidentified hole depth parameter")
    scalar=dict(unit="m",value=ending["depth_m"],offset=proof["offset"],stream=proof["stream"])
    Require(not row["values"] or row["values"]=={name:scalar},"driving parameter and typed depth differ")
    row["values"]={name:scalar}
    row["signature"].update(parameters={name:"m"},termination=ending["termination_code"],depth_slot=proof["slot"])
    return row


def Observations(case,control,build):
    rows=[]
    observed=set()
    for sample in case["samples"]:
        raw=sample["raw"]
        Require(sha256(raw).hexdigest()==sample["source"] and sample["build"]==build,"hole archive or build changed")
        native=sample["native"]
        feature,=[f for f in native["feature_tree"] if not f["suppressed"] and f["type"]=="SketchHole"]
        op=feature["operation"]
        Require(op["kind"]=="simple_hole" and op["type"]==0 and not op["reverse_direction"] and not op["draft"],
                "unsupported hole end condition")
        matching=[e for e in control["expectation"] if math.isclose(e["diameter_mm"]/1000,op["diameter_m"],rel_tol=1e-10)]
        Require(matching,"unexpected reopened diameter")
        expected=matching[0]
        Require(math.isclose(op["depth_m"],expected["depth_mm"]/1000,rel_tol=1e-11)
                and native["body_count"]==1 and math.isclose(native["volume_mm3"],expected["volume_mm3"],rel_tol=1e-8)
                and math.dist(native["center_of_mass_mm"],expected["center_of_mass_mm"])<1e-6,
                "reopened hole geometry contradicts the control")
        observed.add(expected["diameter_mm"])
        rows.append(dict(Inputs(raw),build=build,checkpoint=case["checkpoint"],source=sample["source"],
                         observed=dict(depth_m=op["depth_m"])))
    Require(len(observed)>=2 and observed=={e["diameter_mm"] for e in control["expectation"]},
            "independent diameter edit missing")
    return rows


def ReadPair(plan,pin,receipts,host,capture_root,claims,store_path,roles,prior):
    controls={item["role"]:item for item in Replay(plan,pin)["cases"]}
    Require(set(receipts)==set(roles),"wrong depth receipt roster")
    store=Path(store_path).absolute()
    Require(store.resolve(strict=True)==store,"redirected depth exposure database")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
        record,guard,snapshot=Context(db,plan,capture_root)
        banned=Exposure(db)|set(prior)
        if roles==ROLES[:2]:
            for role in ROLES[2:]:
                Require(banned.isdisjoint(controls[role]["tokens"]),"depth validation already exposed")
                banned.update(controls[role]["tokens"])
        tokens=set()
        rows=[]
        for role in roles:
            case=Receipt(plan,pin,role,controls[role],receipts[role],host,claims,discriminator="hole-depth")
            Require((banned|tokens).isdisjoint(case["tokens"]),"depth controls overlap previous evidence")
            tokens.update(case["tokens"])
            rows.extend(Observations(case,controls[role],plan["build"]))
        Require(len({r["source"] for r in rows})==len(rows),"duplicate depth source")
        CheckFrozen(record)
        Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,
                "depth evidence changed during replay")
    return rows,sorted(tokens)


def Train(plan,plan_pin,training_receipts,host_pin,capture_root,claim_directory,store_path):
    rows,tokens=ReadPair(plan,plan_pin,training_receipts,host_pin,capture_root,claim_directory,store_path,ROLES[:2],())
    bindings=Fit(rows)
    Require(set(bindings)=={"depth_m"},"no unique driving parameter for blind depth")
    signatures=[]
    for row in rows:
        if row["signature"] not in signatures:
            signatures.append(row["signature"])
    model=dict(recipe="hole-depth-qualification",build=plan["build"],bindings=bindings,signatures=signatures)
    return dict(status="training_candidate",plan_sha256=plan_pin,model=model,host_sha256=host_pin,
                training_tokens=tokens,training_receipts=training_receipts,training_matches=Verify(model,rows),
                publication=False,native_acceptance="not_established")


def Validate(plan,plan_pin,validation_receipts,host_pin,capture_root,claim_directory,store_path,frozen,model_pin):
    Require(digest(frozen)==model_pin and frozen==Train(plan,plan_pin,frozen["training_receipts"],host_pin,
            capture_root,claim_directory,store_path),"frozen blind depth model changed")
    rows,tokens=ReadPair(plan,plan_pin,validation_receipts,host_pin,capture_root,claim_directory,store_path,
                         ROLES[2:],frozen["training_tokens"])
    return dict(status="qualified_candidate",plan_sha256=plan_pin,model_sha256=model_pin,model=frozen["model"],
                validation_matches=Verify(frozen["model"],rows),validation_tokens=tokens,
                validation_receipts=validation_receipts,publication=False,native_acceptance="not_established")
