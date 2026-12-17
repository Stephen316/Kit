# SPDX-License-Identifier: MIT
"""Reserve one pair per owner profile and reuse the owner's verified receipts."""
import json, subprocess, sys
from pathlib import Path
from CaseEvidence import ControlTokens
from OperationFields import Examples, Verify, Require
from ProgressCapture import Capture, Read, Write
from Records import digest


def Qualify(profile, batch, entry):
    trial = entry["inference"]
    Require(profile["rule"] == trial["rule"] == digest(trial["candidate"]), "radius profile mismatch")
    config = Path(profile["config"]).resolve(strict=True)
    settings = Read(config, profile["sha256"])
    root = Path(profile["directory"]).resolve(strict=True)
    freeze = root / "Frozen.json"
    pins = dict(snapshot=batch["snapshot"], baseline=batch["baseline"], rule=trial["rule"],
                config=profile["sha256"], plans=batch["plans_sha256"])
    if not freeze.exists():
        Require(len(entry["cases"]) == 2, "one independent pair required")
        Write(freeze, dict(pins=pins, revision=batch["revision"], cases=entry["cases"]))
    frozen = Read(freeze)
    Require(frozen["pins"] == pins and len(frozen["cases"]) == 2, "changed radius reservation")
    tokens, checks = set(), []
    for item in frozen["cases"]:
        case = dict(item["selection"]["case"])
        case.pop("id")
        Require(case["recipe"] == "fillet-constant", "unexpected radius recipe")
        raw = dict(recipe=case["recipe"], parameters=case["parameters"])
        normalized = json.loads(subprocess.check_output([sys.executable,"-I","-B","-c",
            "import sys,json;sys.path.insert(0,sys.argv[1]);from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid;print(json.dumps(ValidateSolid(json.load(sys.stdin))))",
            str(Path(settings["capture_root"])/"re/automation")],input=json.dumps(raw).encode(),timeout=60))
        fresh = ControlTokens(case)
        Require(normalized == case and tokens.isdisjoint(fresh), "changed or overlapping radius program")
        tokens.update(fresh)
        checks.append((raw,case))
    Require(tokens.isdisjoint(trial["exposure"]), "radius validation overlaps learning")
    from convert.adapters.solidworks import SldprtArchive
    from hashlib import sha256
    streams=set(trial["exposure"])
    receipts, seen = [], set(trial["sources"])
    for index,(raw,case) in enumerate(checks):
        folder = root / str(index)
        folder.mkdir(exist_ok=True)
        Require(folder.resolve() == folder, "redirected radius owner")
        Read(config, profile["sha256"])
        report = Capture(config, folder, dict(snapshot=batch["snapshot"], case=raw,
            discriminator="Verify frozen fillet radius binding and copies across edits and variants " + trial["rule"]))
        Require(report["case"] == case, "different native challenge")
        sources = {a["file"]:Path(a["path"]).read_bytes() for a in report["archives"]}
        current = {"resolved:"+sha256(SldprtArchive.from_bytes(data).streams["Contents/Config-0-ResolvedFeatures"]).hexdigest()
                   for data in sources.values()}
        Require(streams.isdisjoint(current), "radius validation stream overlap")
        streams.update(current)
        rows = Examples(report["measurements"],sources,digest(report),repair=True)
        values = Verify(trial["candidate"]["plan"],rows)
        Require(len({r["observed"]["radius_m"] for r in rows}) >= 2, "missing radius edit")
        for value in values:
            Require(value["source"] not in seen and set(trial["candidate"]["mirror_deltas"]) <=
                    set(value["fields"]["radius_m"]["mirror_deltas"]), "duplicate save or radius disagreement")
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
    trial.update(status="qualified_field", validation=receipts, publication=digest(proof))
    entry.update(status="qualified_field",reason="independent radius comparisons passed",cases=frozen["cases"])
