# SPDX-License-Identifier: MIT
"""Reproduce the conditional research projection before proposing a new owner contract."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from CaseEvidence import CaseToken
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from QualifiedRead import LoadProof, ROOT, ReadBytes, Require
from Records import digest


def CutTokens(case):
    case = ValidateSolid({k: v for k, v in case.items() if k != "id"})
    Require(case["recipe"] == "P04", "expected a paired cut control")
    params, options = case["parameters"], case["options"]
    states = [(params, options),
              (params, dict(options, basis="YZ", direction=1, termination="blind")),
              (params, dict(options, termination="through_all"))]
    for key, value in params.items():
        if key == "cut_depth_mm" and options["termination"] == "through_all":
            continue
        changed = (value + params[key[4:]]) / 2 if key.startswith("cut_") else value * 1.1
        states.append((dict(params, **{key: changed}), options))
    tokens = set()
    for values, state in states:
        tokens.add(CaseToken(dict(recipe="P04", parameters=values, options=state)))
        if state["termination"] == "through_all":
            shape = {k: float(v) for k, v in values.items() if k != "cut_depth_mm"}
            tokens.add("p04-through-all:" + digest(dict(parameters=shape, options=state)))
    return tokens


def conditional(args, db, baseline, record, control, missing, *, quiet=False, cache_directory=None, source_pins=()):
    evidence=json.loads(ReadBytes(ROOT/"re/automation/Acceptance/MeasuredSource/ConditionalCut.json"))
    original_record = LoadProof(db, evidence["baseline"], "P04")
    Require(not evidence["held"] and evidence["registry_admission"] is False
            and record["fields"]["P04"] == original_record["fields"]["P04"] == ["cut_depth_mm@BlindCut"]
            and record["registry"]["rules"]["P04"] == original_record["registry"]["rules"]["P04"]
            and record["registry"]["snapshot"] == original_record["registry"]["snapshot"]
            and record["reader_revision"] == original_record["reader_revision"],
            "the held cut does not match the retained conditional rule and evidence")
    script=Path(__file__).with_name("VerifyCuts.py").resolve()
    for path in (script,script.with_name("CutTermination.py")):
        relative=path.relative_to(ROOT).as_posix()
        original=subprocess.check_output(["git","-C",ROOT,"show",evidence["revision"]+":"+relative])
        Require(ReadBytes(path).replace(b"\r\n",b"\n")==original.replace(b"\r\n",b"\n"),"conditional implementation changed")
    def Replay():
        with TemporaryDirectory() as work:
            result = Path(work) / "Result.json"
            subprocess.run([sys.executable, "-B", script, "--store", args.store.resolve(strict=True),
                "--baseline", baseline, "--revision", args.revision, "--output", result],
                cwd=ROOT, check=True, timeout=240, stdout=subprocess.DEVNULL if quiet else None)
            return ReadBytes(result)

    def Validate(raw):
        report = json.loads(raw)
        Require(report["revision"] == args.revision and report["baseline"] == baseline
                and not report["held"] and report["registry_admission"] is False, "conditional replay failed")
        reference = dict(report, revision=evidence["revision"], baseline=evidence["baseline"])
        encoded = json.dumps(reference, sort_keys=True, allow_nan=False).encode()
        Require(sha256(encoded).hexdigest() == evidence["sha256"], "conditional replay changed")
        return report

    cache = None
    if cache_directory is None:
        raw = Replay()
        current = Validate(raw)
    else:
        from P04ReplayCache import CachedCutReplay
        current, raw, cache = CachedCutReplay(args, baseline, record, evidence["sha256"],
                                             directory=cache_directory, run_replay=Replay, validate=Validate)
    selected,=[c for c in current["matched"] if c["case"]==control["source"]]
    through={s["source"] for s in selected["saves"] if s["end_condition"]==1 and s["depth_m"] is None}
    Require(through and through=={m["source"] for m in missing} and
        all(m["field"]=="cut_depth_mm@BlindCut" for m in missing),"unexpected missing cut owner")
    proof = dict(contract="conditional-cut",registry_admission=False,
        observation="blind requires exact depth, through-all requires absent depth",
        reference_revision=evidence["revision"],reference_sha256=evidence["sha256"],
        reference_baseline=evidence["baseline"],
        replay_revision=args.revision,replay_sha256=sha256(raw).hexdigest(),counts=current["counts"])

    if source_pins:
        matched={}
        for item in current["matched"]:
            for save in item["saves"]:
                if save["source"] in source_pins:
                    Require(save["source"] not in matched,"ambiguous retained cut source")
                    matched[save["source"]]=save
        proof["working_matches"]=matched
    if cache is not None:
        proof["replay_cache"] = cache
    return proof
