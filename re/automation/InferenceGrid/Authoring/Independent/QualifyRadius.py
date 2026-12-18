# SPDX-License-Identifier: MIT
"""Reserve one pair per owner profile and reuse the owner's verified receipts."""
import json, subprocess, sys
from pathlib import Path
from CaseEvidence import ControlTokens
from OperationFields import Examples, Verify, Require
from ProgressCapture import Capture, Read, Write
from Records import digest


def Qualify(profile, batch, entry, recipe="fillet-constant"):
    radius=recipe=="fillet-constant"
    field={"fillet-constant":"radius_m","revolve-midplane":"angle1_rad"}[recipe]
    trial = entry["inference"]
    from RadiusReservation import RequestKey, Reservations, Reuse
    automatic=profile.get("automatic") is True
    budget=profile.get("capture_budget",0 if automatic else 2)
    Require(type(budget) is int and budget in (0,2),"expected zero or two radius capture slots")
    Require(trial["rule"]==digest(trial["candidate"]) and
            (profile["rule"]==trial["rule"] if "rule" in profile else automatic),"field profile mismatch")
    Require(trial["candidate"]["plan"]["recipe"]==recipe and
            set(trial["candidate"]["plan"]["bindings"])=={field},"outside radius policy")
    config = Path(profile["config"]).resolve(strict=True)
    settings = Read(config, profile["sha256"])
    root = Path(profile["directory"]).resolve(strict=True)
    freeze = root / "Frozen.json"
    pins = dict(snapshot=batch["snapshot"], baseline=batch["baseline"], rule=trial["rule"],
                config=profile["sha256"], plans=batch["plans_sha256"])
    if automatic and not freeze.exists():
        previous=Reservations(config,pins,recipe)
        if previous is not None:
            Require(previous!=root,"missing local reservation")
            original=Read(previous/"Frozen.json")
            Write(freeze,dict(pins=pins,revision=batch["revision"],cases=original["cases"],
                              reuse=str(previous),original=digest(original)))
        elif not budget:
            entry.update(status="held",reason="new field pair requires two capture slots")
            return
    if not freeze.exists():
        Require(len(entry["cases"]) == 2, "one independent pair required")
        Write(freeze, dict(pins=pins, revision=batch["revision"], cases=entry["cases"]))
    frozen = Read(freeze)
    Require(frozen["pins"] == pins and len(frozen["cases"]) == 2, "changed field reservation")
    owner=root
    if "reuse" in frozen:
        owner=Path(frozen["reuse"])
        original=Read(owner/"Frozen.json")
        Require(automatic and Reservations(config,pins,recipe)==owner and digest(original)==frozen["original"]
                and original["cases"]==frozen["cases"],"changed prior qualification reservation")
    tokens, checks = set(), []
    for item in frozen["cases"]:
        case = dict(item["selection"]["case"])
        case.pop("id")
        Require(case["recipe"] == recipe, "unexpected radius recipe")
        raw = dict(recipe=case["recipe"], parameters=case["parameters"])
        normalized = json.loads(subprocess.check_output([sys.executable,"-I","-B","-c",
            "import sys,json;sys.path.insert(0,sys.argv[1]);from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid;print(json.dumps(ValidateSolid(json.load(sys.stdin))))",
            str(Path(settings["capture_root"])/"re/automation")],input=json.dumps(raw).encode(),timeout=60))
        fresh = ControlTokens(case)
        Require(normalized == case and tokens.isdisjoint(fresh), "changed or overlapping field program")
        tokens.update(fresh)
        checks.append((raw,case))
    Require(tokens.isdisjoint(trial["exposure"]), "field validation overlaps learning")
    from convert.adapters.solidworks import SldprtArchive
    from hashlib import sha256
    streams=set(trial["exposure"])
    receipts, seen = [], set(trial["sources"])
    for index,(raw,case) in enumerate(checks):
        folder = owner / str(index)
        Read(config, profile["sha256"])
        request=dict(snapshot=batch["snapshot"],case=raw,discriminator=RequestKey(trial["rule"],recipe))
        if owner!=root or not budget:
            report=Reuse(config,profile,settings,folder,request,case)
        else:
            folder.mkdir(exist_ok=True)
            Require(folder.resolve() == folder, "redirected radius owner")
            report=Capture(config,folder,request)
        Require(report["case"] == case, "different native challenge")
        sources = {a["file"]:Path(a["path"]).read_bytes() for a in report["archives"]}
        current = {"resolved:"+sha256(SldprtArchive.from_bytes(data).streams["Contents/Config-0-ResolvedFeatures"]).hexdigest()
                   for data in sources.values()}
        Require(streams.isdisjoint(current), "field validation stream overlap")
        streams.update(current)
        rows = Examples(report["measurements"],sources,digest(report),repair=radius)
        if not radius:
            for reopened in report["measurements"]["observations"]["reopened_files"].values():
                feature,=[f for f in reopened["feature_tree"] if f["name"]=="RecipeFeature"]
                op=feature["operation"]
                Require(op["kind"]=="revolve" and op["type"]==1 and op["angle2_rad"]==0,
                        "native sweep is outside midplane scope")
        values = Verify(trial["candidate"]["plan"],rows)
        Require(len({r["observed"][field] for r in rows}) >= 2, "missing field edit")
        for value in values:
            Require(value["source"] not in seen and (not radius or set(trial["candidate"]["mirror_deltas"]) <=
                    set(value["fields"]["radius_m"]["mirror_deltas"])), "duplicate save or radius disagreement")
            seen.add(value["source"])
            if any(f["source"]==value["source"] for f in entry["findings"]):
                trial["retries"][value["source"]]=dict(fields=value["fields"],checkpoint=value["checkpoint"],
                    native=digest(report),exposure="validation_replay")
        receipts.append(dict(report=digest(report), matches=values))
    path = root / "Qualified.json"
    proof = dict(freeze=digest(frozen), candidate=trial["candidate"], receipts=receipts)
    if not path.exists():
        Write(path, proof)
    Require(Read(path)==proof, "changed radius proof")
    trial["reservation"]=dict(owner=str(owner),reused=owner!=root,budget=budget)
    trial.update(status="qualified_field", validation=receipts, publication=digest(proof), publication_path=str(path))
    entry.update(status="qualified_field",reason="independent field comparisons passed",cases=frozen["cases"])
