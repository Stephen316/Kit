# SPDX-License-Identifier: MIT
"""Bind independently qualified offset rules to strict working sources."""

from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from ConditionalCutCycle import ClaimName
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProgressCapture import Admit, Worktree
from Records import digest
from TangentFixtureDispatch import Canonical
from WorkingOffsetChallenge import ERRORS, ReadTracked
from WorkingOffsetComparison import FrozenCandidates, Sha, STREAM
from WorkingOffsetQualification import (
    ARTIFACT as QUALIFICATION, COMPARISON, DiscoveryFields, HoldoutRequest, MATRIX, OWNER_FIELDS,
    PLAN_PIN, Attach as Qualify,
)
from WorkingOffsetValidationDispatch import ALLOWANCE, Attach as VerifyOwner
from WorkingTangentDispatch import Present


ARTIFACT = "QualifiedOffsetProjections.json"


def Targets(documents, run, *, switch_key="offset_switches", status="provisional_offset_switch", label="offset"):
    output = run / "Output"
    targets = []
    for row in documents.values():
        observations = [item for item in row.get(switch_key, ()) if item["status"] == status]
        if row.get("strict") is True and observations:
            name = Path(row["directory"])
            Require(name.parts == (row["directory"],) and name.name not in ("", ".", ".."), f"invalid {label} document directory")
            targets.append(dict(source=row["source"], sha256=row["sha256"], document=row["document"], revision=row["revision"],
                                path=str(output / name / "document.json"), observations=observations))
    return sorted(targets, key=lambda row: (row["sha256"], row["source"]))


def PinHoldouts(learning, proof, pins, *, owner="extrusion_owner", marker_name=PLAN_PIN, holdout=HoldoutRequest,
                count=len(MATRIX), label="offset"):
    profile = learning[owner]
    config = Canonical(profile["config"])
    settings = ReadTracked(config, pins, profile["sha256"])
    scope = proof["scope"]
    Require(scope["config"] == profile["sha256"] and scope["capture_revision"] == settings["capture_revision"],
            f"working {label} qualification owner scope changed")
    ReadTracked(config.parent / "Status.json", pins, scope["snapshot"])
    plan_path = Canonical(proof["plan"]["path"])
    plan_pin = proof["plan"]["sha256"]
    plan = ReadTracked(plan_path, pins, plan_pin)
    marker = ReadTracked(plan_path.with_name(marker_name), pins)
    Require(plan["scope"] == scope and len(plan["cases"]) == count
            and marker == dict(scope=digest(scope), plan_sha256=plan_pin), f"{label} qualification holdout reservation changed")
    ctx = SimpleNamespace(config=settings, snapshot=scope["snapshot"])
    for slot, receipt_pin in enumerate(proof["reports"]):
        request, normal = holdout(plan, slot, ctx)
        claim = ReadTracked(config.parent / "ProgressCapture" / ClaimName(normal), pins)
        folder = Canonical(claim["folder"])
        expected = Admit(request["case"], request, normal, settings["capture_revision"], settings["host_sha256"])
        Require(claim == dict(expected, folder=str(folder))
                and ReadTracked(folder / "Admission.json", pins) == expected
                and ReadTracked(folder / "ProgressCaptureRequest.json", pins) == request, f"{label} qualification holdout custody changed")
        report = ReadTracked(folder / "Report.json", pins, receipt_pin)
        Require(report["case"] == normal, f"{label} qualification holdout case changed")
        for saved in report["archives"]:
            path = Canonical(saved["path"])
            Require(path.is_relative_to(folder / "Native") and pins.setdefault(path, saved["sha256"]) == saved["sha256"],
                    f"{label} qualification holdout archive changed")


def ReplayPass(learning, summary, supplied, run, save, digest_file, pins, *, owner="offset_validation_owner",
               marker=ALLOWANCE, qualification=QUALIFICATION, comparison_name=COMPARISON, label="offset",
               verify_owner=VerifyOwner, qualify=Qualify):
    profile = learning.get(owner)
    allowance = Path(profile["directory"]).absolute() / marker if profile else None
    proof_path = run / qualification
    if allowance is not None and Present(allowance):
        verified = verify_owner(learning, summary, run, save, digest_file, dispatch=False)
        Require(verified and verified["status"] == "qualified_typed_switch"
                and verified["dispatch"]["status"] == "sealed", f"working {label} awaits sealed owner qualification")
        record = ReadTracked(allowance, pins)
        original = record["discovery"]["raw"].encode("utf-8")
        Require(sha256(original).hexdigest() == record["discovery"]["sha256"], f"{label} owner discovery receipt changed")
        comparison = json.loads(original)
    else:
        Require(supplied and supplied["status"] == "qualified_typed_switch" and Present(proof_path),
                f"working {label} awaits independent qualification")
        prior = ReadTracked(proof_path, pins, supplied["sha256"])
        Require(prior["status"] == "qualified_typed_switch" and Present(Path(prior["plan"]["path"])),
                f"working {label} lacks a sealed qualification reservation")
        verified = qualify(learning, summary, run, save, digest_file)
        Require(verified and verified["status"] == "qualified_typed_switch", f"working {label} qualification did not independently replay")
        Require(summary and "sha256" in summary, f"working {label} lacks its sealed discovery receipt")
        comparison = ReadTracked(run / comparison_name, pins, summary["sha256"])
    proof_pin = verified["sha256"]
    if supplied and supplied["status"] == "qualified_typed_switch":
        Require(supplied["artifact"] == qualification and supplied["sha256"] == proof_pin, f"{label} qualification receipt changed")
    proof = ReadTracked(proof_path, pins, proof_pin)
    return proof, comparison, proof_path, proof_pin


def VerifyPass(learning, offset_comparison, supplied, reader, run, save, digest_file, pins):
    proof, comparison, proof_path, proof_pin = ReplayPass(learning, offset_comparison, supplied, run, save, digest_file, pins)
    scope = proof["scope"]
    Require(proof["status"] == "qualified_typed_switch" and proof["registry_admission"] is False
            and proof["publication"] is False and proof["native_acceptance"] == "not_established"
            and len(proof["reports"]) == len(set(proof["reports"])) == len(MATRIX) and all(map(Sha, proof["reports"]))
            and scope["reader"] == reader and scope["build"] == learning["build"] and scope["owner"] == OWNER_FIELDS
            and scope["discovery"] == digest(DiscoveryFields(comparison)) and scope["report"] == comparison["report_sha256"],
            "offset qualification does not match the working reader or sealed discovery")
    PinHoldouts(learning, proof, pins)
    candidate = learning["offset_candidates"]
    Require(comparison["candidates_sha256"] == candidate["sha256"], "offset qualification candidate pin changed")
    _, historical, _ = FrozenCandidates(ReadTracked(Canonical(candidate["path"]), pins, candidate["sha256"]), scope["build"])
    exposed = historical | set(comparison["evidence_tokens"]) | set(proof["evidence_tokens"])
    return dict(path=str(proof_path), sha256=proof_pin, scope=scope, reports=proof["reports"]), exposed


def Frame(document, owner):
    step, = [step for step in document.feature_timeline if step.id == owner]
    sketch, = [sketch for sketch in document.sketches if sketch.id == step.sketch_id]
    plane, = [plane for plane in document.support_planes if plane.id == sketch.support_plane_id]
    axes = plane.transform
    coordinates = (axes.origin, axes.x_axis, axes.y_axis, axes.z_axis)
    expected = ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    Require(not sketch.suppressed and getattr(step.definition, "symmetric", None) is False and plane.attributes.get("principal") is True
            and sketch.attributes.get("support_plane_source") == "typed-archive-reference"
            and all(isclose(value, target, rel_tol=0, abs_tol=1e-8)
                    for vector, components in zip(coordinates, expected, strict=True)
                    for value, target in zip((vector.x, vector.y, vector.z), components, strict=True)),
            "working offset lies outside the qualified XY sketch frame")
    return step, sketch.id, plane.id


def SavedOwner(saved, step, switch):
    owner, = [entry for entry in saved["feature_timeline"]["$tuple"] if entry["id"] == step.id]
    span, = [span for span in owner["provenance"]["spans"]["$tuple"] if span["stream"] == STREAM
             and span["record_kind"] == "feature-record"]
    flag = switch["fields"]["offset_reverse"]
    attrs = owner["attributes"]
    Require(owner["name"] == step.name and owner["sketch_id"] == step.sketch_id and owner["suppressed"] is False
            and attrs["native_object_id"] == switch["owner_id"] and attrs["start_condition"] == "offset"
            and attrs["family_code"] == 320 and attrs["operation_code"] == 0 and attrs["termination_code"] == 0
            and attrs["direction_code"] == int(switch["fields"]["reverse_direction"])
            and span["offset"] == flag["feature_offset"] and span["length"] == flag["feature_length"],
            "saved working document does not identify the same typed offset owner")


def BindOffset(saved, document, switch):
    step, sketch, plane = Frame(document, switch["owner"])
    SavedOwner(saved, step, switch)
    flag = switch["fields"]["offset_reverse"]
    Require(all(flag[key] == expected for key, expected in OWNER_FIELDS.items())
            and type(flag["value"]) is bool and type(switch["fields"]["reverse_direction"]) is bool,
            "working offset lacks the qualified typed member")
    return dict(sketch=sketch, plane=plane)


def ReRead(reader, targets, output, excluded, *, project=None, bind=BindOffset, label="offset"):
    sdk = Canonical(reader["root"])
    Worktree(sdk, reader["revision"])
    pins = {}
    ReadTracked(sdk / "re/automation/Corpus.json", pins, reader["manifest_sha256"])
    sys.path.insert(0, str(sdk / "src"))
    import convert
    from convert.adapters.base import ReadOptions
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import SldprtAdapter
    from WorkingOffset import ERRORS as PARSE_ERRORS, Project

    if project is None:
        def project(document, source, pin, observations):
            return Project(document, source, pin)

    source_errors = ERRORS + PARSE_ERRORS
    Require(Path(convert.__file__).resolve().is_relative_to(sdk / "src"), f"wrong qualified {label} working SDK")
    adapter = SldprtAdapter()
    options = ReadOptions(strict=True, include_brep=False, include_tessellation=False,
                          values={"resolve_components": False, "discover_companions": False})
    used = set(excluded)
    results = []
    for target in targets:
        base = dict(source=target["sha256"], path=target["source"], document=target["document"],
                    reader_revision=reader["revision"], registry_admission=False, native_acceptance="not_established")
        try:
            source = Path(target["source"]).resolve(strict=True)
            path = Canonical(target["path"])
            Require(path.is_relative_to(Canonical(output)) and path.name == "document.json"
                    and target["revision"] == reader["revision"], f"working {label} document lies outside the verified reader output")
            saved = ReadTracked(path, pins, target["document"])
            pin = target["sha256"]
            raw = ReadBytes(source, 64 * 1024 * 1024)
            Require(sha256(raw).hexdigest() == pin == saved["source"]["sha256"]
                    and saved["source"]["format_id"] == "solidworks.sldprt", f"working {label} source or document changed")
            stream = sha256(SldprtArchive.from_bytes(raw).require(STREAM)).hexdigest()
            Require(used.isdisjoint({"archive:" + pin, "resolved:" + stream}), f"working {label} repeats evidence already used for qualification")
            document = adapter.read(source, options)
            actual = project(document, source, pin, target["observations"])
            Require(document.source.sha256 == pin and ReadBytes(source, 64 * 1024 * 1024) == raw,
                    f"working {label} source changed during qualified reread")
            pins[source] = pin
            for switch in target["observations"]:
                owner = switch.get("owner", f"sldprt:feature:{switch['owner_id']}")
                bound = dict(base, owner=owner, owner_id=switch["owner_id"])
                try:
                    Require(switch in actual and switch["source"] == pin, f"working {label} observation differs from the strict source")
                    details = bind(saved, document, switch)
                    results.append(dict(bound, status=f"replayed_{label}_switch", resolved_sha256=stream,
                                        fields=switch["fields"], **details))
                except source_errors as error:
                    results.append(dict(bound, status="held", reason=str(error)[:350]))
        except source_errors as error:
            results.append(dict(base, status="held", reason=str(error)[:350]))
    Worktree(sdk, reader["revision"])
    Require(all(sha256(ReadBytes(path)).hexdigest() == pin for path, pin in pins.items()), f"qualified {label} inputs changed after reread")
    return results


def ProjectVerified(reader, targets, run, save, digest_file, proof, excluded, pins, *,
                    script=Path(__file__).resolve(), artifact=ARTIFACT, label="offset"):
    base = dict(status="held", registry_admission=False, native_acceptance="not_established")
    args = (reader, targets, str(run / "Output"), sorted(excluded))
    child = subprocess.run([sys.executable, "-I", "-B", str(script)],
                           input=json.dumps(args, allow_nan=False).encode(), capture_output=True, timeout=180)
    if child.returncode:
        lines = child.stderr.decode(errors="replace").strip().splitlines()
        raise ValueError(lines[-1][:350] if lines else f"qualified working {label} read failed")
    results = json.loads(child.stdout)
    Require(all(sha256(ReadBytes(path)).hexdigest() == pin for path, pin in pins.items()),
            f"{label} qualification inputs changed during projection")
    by_source = {}
    ready = f"qualified_typed_{label}_projection"
    for row in results:
        if row["status"] == f"replayed_{label}_switch":
            row = dict(row, status=ready, qualification_sha256=proof["sha256"],
                       qualification_build=proof["scope"]["build"], source_native_build="not_attested")
        by_source.setdefault(row["source"], []).append(row)
    projected = sum(row["status"] == ready for rows in by_source.values() for row in rows)
    path = run / artifact
    result = dict(base, status="projected" if projected else "held", qualification=proof, sources=by_source, projected=projected)
    if Present(path):
        Require(json.loads(ReadBytes(path)) == result, f"working {label} projection receipt changed")
    else:
        save(path, result)
    return dict(base, status=result["status"], artifact=path.name, sha256=digest_file(path), projected=projected)


def Attach(learning, offset_comparison, offset_qualification, documents, reader, run, save, digest_file):
    """Record qualified working projections alongside the original provisional observations."""
    base = dict(status="held", registry_admission=False, native_acceptance="not_established")
    try:
        targets = Targets(documents, run)
        if not targets:
            return None
        pins = {}
        proof, excluded = VerifyPass(learning, offset_comparison, offset_qualification, reader, run, save, digest_file, pins)
        return ProjectVerified(reader, targets, run, save, digest_file, proof, excluded, pins)
    except ERRORS as error:
        return dict(base, reason=str(error)[:350])


if __name__ == "__main__":
    print(json.dumps(ReRead(*json.load(sys.stdin)), allow_nan=False))
