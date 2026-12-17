# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from CycleContext import Load
from ExperimentPlan import Admission, Normalize
from LearnSwitches import Decode, Features, Observe, Predict, VerifyTrial
from OperationFields import Examples, Require, Retained
from ProgressCapture import Admit, Capture, ValidReport
from ReplayRetained import Candidates, SourceKey
from RetainedCycle import Clean, Pin, Publish, ReadBytes, ROOT
from Records import digest
from SwitchCounterexamples import Rank, ValidateGroups


def ReadSwitch(config, evidence, evidence_hash, output, mode):
    revision = Pin(ROOT)
    Clean(ROOT, revision)
    guard = config.parent
    settings = Load(config)
    raw = ReadBytes(guard / "Status.json")
    snapshot = sha256(raw).hexdigest()
    prior = ReadBytes(evidence)
    Require(sha256(prior).hexdigest() == evidence_hash, "wrong discovery evidence")
    record = json.loads(prior)
    key = "tangent_propagation@RecipeFeature"
    gap = record["gaps"][key]
    Require(gap["discovery_exhausted"] and gap["reason"] == "ambiguous"
            and gap["candidates"] == len(gap["alternatives"]) > 1, "no ambiguous switch")
    state = json.loads(raw)
    groups, _, pins = Candidates(state, None)
    cases = [row for group in groups.values() for row in group if row[2]["case"]["recipe"] == "fillet-constant"]
    fit = record["discovery_proof"]
    Require([list(SourceKey(row)) for row in cases] == [x["source"] for x in fit] + record["reserved_sources"]
            and len(record["reserved_sources"]) >= 3, "changed discovery roster")
    reader = Path(settings["reader"]).resolve(strict=True)
    sdk = settings["pins"]["reader"]
    Clean(reader, sdk)
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected reader")
    baseline = Retained(cases[0], observer=Observe)
    Require(sorted(s["source"] for s in baseline) == fit[0]["archives"]
            and all(s["checkpoint"] == fit[0]["checkpoint"] for s in baseline), "wrong control")
    build = baseline[0]["build"]
    request = dict(snapshot=snapshot, proof=evidence_hash,
        case=dict(recipe="fillet-constant", parameters=cases[0][2]["case"]["parameters"],
                  options=dict(variant="tangent-chain-off")),
        discriminator="switch tangent propagation off before radius and unit edits to separate save order from operation state")
    ctx = SimpleNamespace(config=settings, fields=Load(guard / "FieldCycle.json"), path=config, guard=guard,
                          output=Path(settings["output"]), snapshot=snapshot)
    output.mkdir(exist_ok=True)
    target = output / digest(request["case"])
    target.mkdir(exist_ok=True)
    status, reason = Admission(ctx, request, state)
    result = dict(revision=revision, snapshot=snapshot, reader=sdk, request=request, status=status,
                  reason=reason, native_acceptance="not_established")
    def Check():
        Clean(ROOT, revision)
        Clean(reader, sdk)
        Require(not (guard / "Stop.json").exists() and Load(config) == settings
                and ReadBytes(guard / "Status.json") == raw and ReadBytes(evidence) == prior
                and Candidates(state, None)[2] == pins, "evidence or guard changed")
    Check()
    if mode == "plan":
        print(json.dumps(result))
        return 0 if status == "native_ready" else 3
    if not (target / "Report.json").exists() and status != "native_ready":
        print(json.dumps(result))
        return 3
    normalized = Normalize(ctx, request["case"])
    if mode == "replay":
        admission = Admit(request["case"], request, normalized, settings["capture_revision"], settings["host_sha256"])
        Require(Load(target / "Admission.json") == admission and Load(target / "ProgressCaptureRequest.json") == request,
                "changed admission")
        report = Load(target / "Report.json")
    else:
        report = Capture(config, target, request)
    Check()
    ValidReport(report, target, normalized)
    files = {item["file"]:ReadBytes(Path(item["path"])) for item in report["archives"]}
    samples = Examples(report["measurements"], files, digest(report), observer=Observe)
    ValidateGroups([baseline, samples], build)
    Require(not {s["source"] for s in samples}.intersection(
        source for proof in fit for source in proof["archives"]), "reused discovery save")
    def Initial(group):
        sample, = [s for s in group if s["file"].endswith("-baseline-a.SLDPRT")]
        return sample["truth"][gap["owner"]][gap["field"]]
    Require(Initial(baseline) is True and Initial(samples) is False, "native toggle missing")
    ranked, = Rank(gap["alternatives"], [samples], gap, build, Predict)
    result.update(status="candidate" if len(ranked["survivors"]) == 1 else "held",
                  reason="independent qualification required" if len(ranked["survivors"]) == 1
                  else "no unique surviving projection", comparison=ranked, report=digest(report))
    if len(ranked["survivors"]) == 1:
        step, = ranked["survivors"]
        binding = dict(owner=gap["owner"], field=gap["field"], scope=gap["scope"], step=step)
        rule = dict(build=build, rules={key:binding})
        reserved = [Retained(row, observer=Observe) for row in cases[len(fit):]]
        ValidateGroups([samples, *reserved], build)
        known = {source for proof in fit for source in proof["archives"]}
        checkpoints = {proof["checkpoint"] for proof in fit}
        proofs = []
        for group in reserved:
            Require(all(s["source"] not in known and s["checkpoint"] not in checkpoints for s in group),
                    "holdout overlaps discovery")
            verified = VerifyTrial(rule, group)
            for sample in group:
                feature = sample["inputs"][gap["owner"]]
                data = bytearray(feature["data"])
                data[step["offset"]] ^= step["mask"]
                Require(Predict(step, dict(feature, data=bytes(data))) is not
                        sample["truth"][gap["owner"]][gap["field"]], "mutated control accepted")
            proofs.append(dict(checkpoint=group[0]["checkpoint"], files=verified))
        comparisons = []
        for row, proof in zip(cases[:len(fit)], fit, strict=True):
            group = Retained(row, observer=Observe)
            Require(sorted(s["source"] for s in group) == proof["archives"]
                    and all(s["checkpoint"] == proof["checkpoint"] for s in group), "changed discovery case")
            comparisons.append(dict(checkpoint=proof["checkpoint"], files=VerifyTrial(rule, group)))
        result.update(status="verified_projection", reason="retained holdouts agreed", rule=rule,
                      holdouts=proofs, discovery=comparisons)
    Check()
    Publish(target / "SwitchComparison.json", result)
    print(json.dumps(result))
    return 0 if result["status"] == "verified_projection" else 3


def Project(receipt, pin, source, build, reader):
    payload = ReadBytes(receipt)
    Require(sha256(payload).hexdigest() == pin, "changed switch receipt")
    proof = json.loads(payload)
    Require(proof["revision"] == Pin(ROOT) and proof["status"] == "verified_projection"
            and len(proof["holdouts"]) >= 3 and proof["discovery"]
            and proof["comparison"]["survivors"] == [proof["rule"]["rules"]["tangent_propagation@RecipeFeature"]["step"]],
            "unverified switch")
    Clean(ROOT, proof["revision"])
    Clean(reader, proof["reader"])
    sys.path.insert(0, str(reader / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(reader / "src"), "unexpected reader")
    raw = ReadBytes(source)
    def Extract():
        return Decode(proof["rule"], Features(raw, {"RecipeFeature"}), build)
    fields = Extract()
    Require(fields == Extract() and ReadBytes(source) == raw and ReadBytes(receipt) == payload, "unstable switch")
    Clean(reader, proof["reader"])
    Clean(ROOT, proof["revision"])
    return dict(source=sha256(raw).hexdigest(), rule=digest(proof["rule"]), fields=fields,
                native_acceptance="not_established")


if __name__ == "__main__":
    if sys.argv[1] == "project":
        receipt, pin, source, build, reader = sys.argv[2:]
        print(json.dumps(Project(Path(receipt), pin, Path(source), build, Path(reader).resolve(strict=True))))
        sys.exit(0)
    config, proof, pin, output, mode = sys.argv[1:]
    Require(mode in ("plan", "capture", "replay"), "unknown mode")
    sys.exit(ReadSwitch(Path(config).resolve(strict=True), Path(proof).resolve(strict=True), pin,
                        Path(output).resolve(), mode))
