# SPDX-License-Identifier: MIT
"""Read frozen blind-control owner receipts without starting a capture."""
import json
from hashlib import sha256
from pathlib import Path

from BlindDepthLearning import LearnEvidence, ObserveSamples
from CaseEvidence import ControlTokens, Observe
from OperationFields import Examples, Require, ReadBytes
from ProgressCapture import CaseKey, Read, ValidReport
from ReplayRetained import SourceKey
from Records import digest


def RequestKey(pin, role, index):
    return "frozen blind depth " + pin + " " + role + " " + str(index)


def ReadRole(frozen, pin, role, directory, claims_directory, snapshot, host_pin, report_pins):
    from convert.adapters.solidworks import SldprtArchive
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    cases = frozen["roles"][role]
    result = []
    for index, candidate in enumerate(cases):
        selected = candidate["selection"]["case"]
        case = {k:v for k,v in selected.items() if k != "id"}
        Require(digest(selected) == frozen["case_sha256"][role][index], "frozen case changed")
        identity = sha256(json.dumps(CaseKey(case), sort_keys=True).encode()).hexdigest()
        claim = Read(claims_directory / (identity + ".json"))
        folder = directory / role / str(index)
        Require(folder.resolve(strict=True) == folder and Path(claim["folder"]) == folder,
                "owner claim folder changed")
        request = claim["request"]
        Require(claim["normalized"] == case and claim["revision"] == frozen["revision"]
                and claim["host_sha256"] == host_pin and request["snapshot"] == snapshot
                and request["discriminator"] == RequestKey(pin,role,index)
                and request["case"] == claim["case"] and ValidateSolid(claim["case"]) == case
                and request["capture_plan_digest"] == candidate["capture_plan_digest"],
                "owner claim differs from frozen control")
        admission = Read(folder / "Admission.json")
        Require(admission == {k:v for k,v in claim.items() if k != "folder"}, "owner admission changed")
        report_path = folder / "Report.json"
        report_bytes = ReadBytes(report_path)
        Require(sha256(report_bytes).hexdigest() == report_pins[role][index], "owner report pin changed")
        report = json.loads(report_bytes)
        ValidReport(report, folder, case)
        Require(report["measurements"]["configured_case"] == case, "native measurement case changed")
        sources = {a["file"]:Path(a["path"]).read_bytes() for a in report["archives"]}
        Require(len(sources) == len(report["archives"]), "duplicate owner archive names")
        checkpoint = digest(report)
        samples = Examples(report["measurements"], sources, checkpoint, observer=Observe)
        Require(len({s["source"] for s in samples}) == len(samples), "duplicate native saves")
        tokens = set(ControlTokens(case)) | {"checkpoint:" + checkpoint, "source:" + digest([identity,checkpoint])}
        for sample in samples:
            tokens.add("archive:" + sample["source"])
            stream = SldprtArchive.from_bytes(sample["raw"]).streams["Contents/Config-0-ResolvedFeatures"]
            tokens.add("resolved:" + sha256(stream).hexdigest())
        Require(ReadBytes(report_path) == report_bytes and Read(claims_directory / (identity + ".json")) == claim,
                "owner evidence changed during read")
        result.append(dict(tokens=sorted(tokens), source=[identity,checkpoint],
                           observations=ObserveSamples(samples, frozen["build"])))
    return result


def Consume(freeze_path, freeze_pin, source_row, directory, claims_directory, exposed, snapshot, host_pin, report_pins):
    freeze_path = Path(freeze_path).absolute()
    directory = Path(directory).absolute()
    claims_directory = Path(claims_directory).absolute()
    frozen = Read(freeze_path)
    payload = {k:v for k,v in frozen.items() if k != "freeze_sha256"}
    Require(frozen.get("freeze_sha256") == freeze_pin == digest(payload), "frozen manifest changed")
    Require(frozen["version"] == 1 and frozen["capture_authorized"] is False
            and list(SourceKey(source_row)) == frozen["source"]
            and digest(source_row[2]) == frozen["source_case_sha256"]
            and sha256(ReadBytes(source_row[0] / "AuthoringPlan.json")).hexdigest() == frozen["source_plan_sha256"],
            "frozen source changed")
    Require(set(frozen["roles"]) == {"training", "validation"} and
            all(len(frozen["roles"][role]) == 2 for role in frozen["roles"]), "invalid frozen roles")
    Require(set(report_pins) == {"training", "validation"} and all(len(report_pins[r]) == 2 for r in report_pins), "four owner report pins required")
    train_tokens = {t for c in frozen["roles"]["training"] for t in c["tokens"]}
    valid_tokens = {t for c in frozen["roles"]["validation"] for t in c["tokens"]}
    Require(train_tokens.isdisjoint(valid_tokens) and valid_tokens.isdisjoint(exposed), "validation cases exposed")
    training = ReadRole(frozen,freeze_pin,"training",directory,claims_directory,snapshot,host_pin,report_pins)
    Require(all(set(case["tokens"]).issubset(exposed) for case in training), "training evidence not exposed")
    validation = ReadRole(frozen,freeze_pin,"validation",directory,claims_directory,snapshot,host_pin,report_pins)
    result = LearnEvidence(training,validation,frozen["build"],exposed)
    target = frozen["shape"]
    result["models"] = [m for m in result["models"] if [m["shape"][0], m["shape"][2], m["shape"][3], m["shape"][-1]] == target]
    Require(result["models"], "no candidate matches the frozen working shape")
    Require(Read(freeze_path) == frozen, "freeze changed during read")
    return dict(freeze=freeze_pin, learning=result, publication=False)

