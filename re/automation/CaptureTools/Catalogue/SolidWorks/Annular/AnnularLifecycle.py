# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import file_digest, sha256
from json import dumps, loads
from math import isclose, radians
from os import close
from pathlib import Path
from sys import path

ROOT = Path(__file__).resolve().parents[6]
path.insert(0, str(ROOT / "re/automation"))

from CaptureTools.Catalogue.SolidWorks.CheckSolidShape import CheckSolidShape
from CaptureTools.Catalogue.SolidWorks.RunSolidPhase import RunSolidPhase
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from Supervisor import lock
from Ledger import Ledger
from Records import digest

REQUEST = ROOT / "re/solidworks/WriterResearch/AnnularLifecycleWitness"
PHASES = ("annular-restore", "annular-reopen")
RESTORED = "P05-solidworks-final-restored.SLDPRT"
OPEN_OK = {"errors": 0, "warnings": 0}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def bytes_sha(raw):
    return sha256(raw).hexdigest()


def read(path):
    return loads(path.read_bytes())


def read_pinned(path, pin):
    raw = path.read_bytes()
    require(bytes_sha(raw) == pin, f"{path.name} differs from its evidence pin")
    return loads(raw)


def prepare(plan_path, revision):
    pins = read(REQUEST / "PreparedPlanPins.json")
    rows = read_pinned(REQUEST / "AuthoringCases.json", pins["authoring_cases_sha256"])
    obligations = read_pinned(
        REQUEST / "AcceptanceObligations.json", pins["acceptance_obligations_sha256"]
    )
    plan = read(plan_path)
    if revision == pins["collector_revision"]:
        require(bytes_sha(plan_path.read_bytes()) == pins["authoring_plan_sha256"],
                "historical authored plan differs from its frozen bytes")
    catalogue = obligations["catalogue"]
    require(plan["source_revision"] == revision and plan["mode"] == "holdout"
            and plan["catalogues"] == {"solidworks": catalogue["sha256"]},
            "annular catalogue plan differs from its pinned source, mode or catalogue")
    for record in (obligations["pair_specifications"], obligations["feature_specifications"],
                   catalogue, obligations["stock_bracket"]):
        require(bytes_sha((ROOT / record["path"]).read_bytes()) == record["sha256"],
                f"annular input differs from its pin {record['path']}")
    cases = {}
    selected = []
    for row, frozen, expectation in zip(rows["cases"], pins["samples"],
                                         obligations["expectations"], strict=True):
        case = ValidateSolid({"recipe": "P05", "options": row["options"],
                              "parameters": row["parameters"]})
        sample = "solidworks:" + digest(case)[:16]
        selection = {"application": "solidworks", "feature": row["feature"],
                     "case": {"id": sample.split(":")[1], **case}}
        require(sample == frozen["id"] and plan["samples"].get(sample) == selection,
                "catalogue plan attempted to substitute a frozen annular input")
        cases[sample] = (case, expectation)
        selected.append(selection)
    require(set(plan["samples"]) == set(cases)
            and plan["inputs_sha256"] == digest([revision, "holdout", selected]),
            "catalogue annular plan has additional or reordered input intent")
    bracket = obligations["stock_bracket"]
    check = read_pinned(ROOT / bracket["reference_measurements_path"],
                        bracket["reference_measurements_sha256"])
    require(check["executable_file_version"] == obligations["application"]["build"],
            "annular stock receipt uses a different application build")
    for role in ("healthy_control_before", "healthy_control_after"):
        stock(check["observations"][role], bracket)
    return plan, obligations, cases


def close_to(actual, expected, absolute=1e-6):
    return isclose(actual, expected, rel_tol=1e-9, abs_tol=absolute)


def geometry(observed, expected):
    require(observed["body_count"] == 1
            and close_to(observed["volume_mm3"], expected["volume_mm3"])
            and len(observed["center_of_mass_mm"]) == 3
            and all(close_to(v, x) for v, x in zip(
                observed["center_of_mass_mm"], expected["center_mm"], strict=True)),
            "annular geometry differs from frozen independent expectations")


def stock(observed, expected):
    require(observed["native_sha256"] == expected["sha256"]
            and observed["open_status"] == OPEN_OK,
            "annular stock bracket has different bytes or native diagnostics")
    geometry(observed, expected)


def native_driver(full_name):
    return tuple(full_name.split("@")[:2])


def model(observed, case, expected):
    CheckSolidShape(case, observed)
    geometry(observed, expected)
    sketch, = observed["sketches"]
    require(sketch["name"] == "AnnulusProfile" and sketch["region_count"] == 1,
            "annular profile ownership or region count differs")
    by_name = {}
    for feature in observed["feature_tree"]:
        name = feature["name"]
        if name in {"AnnulusProfile", "Revolution"}:
            require(name not in by_name, "annular history repeats an owned feature")
            by_name[name] = feature
    sketch_owner, revolution = (by_name[name] for name in ("AnnulusProfile", "Revolution"))
    require(sketch_owner["type"] == "ProfileFeature" and revolution["operation"] is not None
            and revolution["operation"]["reverse_direction"] is False
            and close_to(revolution["operation"]["angle_rad"],
                         radians(case["parameters"]["angle_deg"]), 1e-9),
            "annular operation ownership, direction or angle differs")
    owners = {}
    for parameter in case["parameters"]:
        feature = revolution if parameter == "angle_deg" else sketch_owner
        driver, = (value for value in feature["dimensions"] if value["name"] == parameter)
        full_name = driver["full_name"]
        require(driver["driven_state"] == 2 and native_driver(full_name) ==
                (parameter, feature["name"]), "annular dimension has the wrong native owner")
        owners[parameter] = native_driver(full_name)
    axis = observed.get("axis")
    if axis is not None:
        construction, = (entity for entity in sketch["entities"] if entity["construction"])
        outline = [entity for entity in sketch["entities"] if not entity["construction"]]
        endpoints = {tuple(round(value, 6) for value in construction[name])
                     for name in ("start_world_mm", "end_world_mm")}
        require(axis["construction"] is True and axis["is_boss"] is True
                and axis["id"] == construction["id"]
                and axis["selection_type"] == revolution["operation"]["axis_type"]
                and axis["selection_type"] in (10, 24)
                and axis["operation_type"] in (0, 3) and axis["thin"] is False
                and "AnnulusProfile" in axis["feature_parents"]
                and endpoints == {(0, 0, 0), (0, 0, 20)}
                and any(relation["type"] == 17 and any(
                    entity.get("id") == axis["id"] and "segment_type" in entity
                    for entity in relation["entities"]) for relation in sketch["relations"]),
                "annular axis differs from the native fixed world-Z construction segment")
        p = case["parameters"]
        corners = [(round(x, 6), 0, round(z, 6)) for x, z in (
            (p["inner_radius_mm"], 0), (p["outer_radius_mm"], 0),
            (p["outer_radius_mm"], p["height_mm"]),
            (p["inner_radius_mm"], p["height_mm"]))]
        edges = {frozenset((corners[i - 1], corners[i])) for i in range(4)}
        require(len(outline) == 4 and edges == {frozenset(
            tuple(round(value, 6) for value in entity[name])
            for name in ("start_world_mm", "end_world_mm")) for entity in outline},
            "annular profile lost a shared corner or horizontal/vertical edge")
    return owners


def edited_case(case, parameter, expectation):
    return {**case, "parameters": {**case["parameters"], parameter: expectation["value"]}}


def catalogue_measure(accepted, case, expected, bracket, application):
    report = accepted["measurements"]
    require(report["exact_application_build"] == application["revision"]
            and report["executable_file_version"] == application["build"],
            "catalogue annular source uses the wrong SOLIDWORKS build")
    observed = report["observations"]
    stock(observed["healthy_control_before"], bracket)
    stock(observed["healthy_control_after"], bracket)
    for reading in (observed["baseline"], observed["fresh_reopen"]["measurements"],
                    observed["unchanged_rebuild"]):
        model(reading, case, expected["baseline"])
    require(observed["fresh_reopen"]["open_status"] == OPEN_OK,
            "catalogue annular baseline has fresh-open diagnostics")
    for edit in observed["edits"]:
        name = edit["parameter"]
        values = expected["edits"][name]
        model(edit["edited"], edited_case(case, name, values), values)
        model(edit["restored"], case, expected["baseline"])
        model(observed["reopened_files"][edit["saved_file"]], edited_case(case, name, values), values)


def own_phase(directory, phase, row):
    owner = read(directory / f"{phase}-owner.json")
    native = read(directory / f"{phase}-native.json")
    require(owner["phase"] == native["phase"] == row["phase"] == phase
            and owner["pid"] == native["pid"] == row["pid"]
            and owner["owned_process_exit_observed"] is True
            and owner["forced_owned_cleanup"] is False
            and native["initial_documents"] == 0
            and native["background_control"] is True
            and native["normal_exit_requested"] is True
            and native["cleanup_errors"] == [] and "failure" not in native,
            "annular continuation lacks a clean owned process exit")
    return {"pid": owner["pid"], "created": owner["created"]}


def owned_model(observed, case, expected):
    require("axis" in observed, "annular continuation lacks a native axis observation")
    return model(observed, case, expected)


def verification(directory, accepted, case, expected, bracket, application):
    catalogue_measure(accepted, case, expected, bracket, application)
    require(all(owner["forced_owned_cleanup"] is False for owner in accepted["native_owners"]),
            "annular source uses forced process cleanup")
    source = directory / "P05"
    measurements_pin = bytes_sha((source / "measurements.json").read_bytes())
    receipt_pin = bytes_sha((source / "receipt.json").read_bytes())
    restore_raw = (source / "annular-restore.json").read_bytes()
    restore, reopen = loads(restore_raw), read(source / "annular-reopen.json")
    identities = [*accepted["native_owners"]]
    for phase, row in zip(PHASES, (restore, reopen), strict=True):
        identities.append(own_phase(directory, phase, row))
        require(row["schema"] == "kit.research.solidworks.annular-continuation.v1"
                and row["configuration_sha256"] == accepted["configuration_sha256"]
                and row["catalogue_measurements_sha256"] == measurements_pin
                and row["catalogue_receipt_sha256"] == receipt_pin
                and row["exact_application_build"] == application["revision"]
                and row["executable_file_version"] == application["build"]
                and row["open_status"] == OPEN_OK,
                "annular continuation input, build or native open diagnostics differ")
    require(len({item["pid"] for item in identities}) == 4
            and all(a["created"] < b["created"] for a, b in zip(identities, identities[1:])),
            "annular final save and reopen did not use independent owned processes")
    stock(restore["healthy_control_before"], bracket)
    stock(reopen["healthy_control_after"], bracket)
    baseline = expected["baseline"]
    owners = owned_model(restore["baseline"], case, baseline)
    seen = set()
    for edit in restore["edits"]:
        name = edit["parameter"]
        values = expected["edits"][name]
        require(name not in seen and close_to(edit["value"], values["value"], 1e-9)
                and native_driver(edit["full_name"]) == owners[name], "annular independent edit differs")
        seen.add(name)
        for reading, current, geometry in (
            (edit["edited"], edited_case(case, name, values), values),
            (edit["restored"], case, baseline),
        ):
            require(owned_model(reading, current, geometry) == owners,
                    "annular edit or restoration changed the native driver identities")
    require(seen == set(expected["edits"]), "annular continuation lacks a driver restoration")
    for reading in (restore["final_restored"], reopen["as_opened"], reopen["rebuilt"]):
        require(owned_model(reading, case, baseline) == owners,
                "annular final lifecycle changed the native driver identities")
    baseline_archive, = (row for row in accepted["archives"]
                         if row["file"] == "P05-solidworks-baseline-a.SLDPRT")
    archive = source / RESTORED
    require(not archive.is_symlink() and archive.resolve().parent == source,
            "annular final archive escapes its capture directory")
    raw = archive.read_bytes()
    saved = restore["saved"]
    require(restore["catalogue_baseline_sha256"] == baseline_archive["sha256"]
            and 0 < len(raw) <= 64 * 1024 * 1024
            and saved == {"file": RESTORED, "sha256": bytes_sha(raw), "size_bytes": len(raw),
                          "save_errors": 0, "save_warnings": 0}
            and reopen["archive_sha256"] == saved["sha256"]
            and reopen["restoration_sha256"] == bytes_sha(restore_raw),
            "annular final archive or restoration receipt changed")
    evidence = {name: bytes_sha((directory / name).read_bytes())
                for name in ("ConfiguredCase.json", "P05/measurements.json", "P05/receipt.json")
                + tuple(f"{phase}-{kind}.json" for phase in ("first", "second", *PHASES)
                        for kind in ("owner", "native"))
                + tuple(f"P05/{phase}.json" for phase in PHASES)}
    return {"restored_archive": saved, "receipts": evidence,
            "baseline_sha256": baseline_archive["sha256"],
            "phases": [{"pid": item["pid"], "created": item["created"]} for item in identities]}


def controller_cases(run, cases, source_pins):
    submissions = read(run / "AuthoringSubmissions.json")["submissions"]
    accepted = {}
    with Ledger(run / "Store") as state:
        for submission in submissions:
            require(set(submission["samples"]) <= cases.keys(),
                    "controller submission extends the frozen annular cases")
            require(len(submission["capture"]) == 1,
                    "annular submission has no unique accepted capture job")
            (capture,) = submission["capture"]
            job = state.status(capture)["jobs"][0]
            require(job["state"] == "completed" and job["kind"] == "capture.catalogue.solidworks.batch",
                    "annular controller batch has not completed")
            result = read_pinned(state.objects.path(job["result"]), job["result"])
            records = result["result"]["records"]
            require(result["session_version"] == 1
                    and result["result"]["outcome"] == "completed" and records["source_pins"] == source_pins,
                    "annular controller batch used different collector source")
            report_artifact = result["output_artifacts"]["report"]
            report = read_pinned(state.objects.path(report_artifact["sha256"]), report_artifact["sha256"])
            for sample in submission["samples"]:
                case, _ = cases[sample]
                proof = records["cases"][sample]
                row, = (row for row in report["cases"] if row["case"] == case)
                require(sample not in accepted and proof["case"] == case
                        and proof["native_verified"] is True
                        and proof["verification_mode"] == "fresh_process",
                        "annular controller evidence is repeated or lacks fresh-process measurements")
                directory = Path(row["archives"][0]["path"]).resolve(strict=True).parents[1]
                require(directory.is_relative_to(run / "NativeAttempts"),
                        "annular controller archive path escapes its native attempt")
                fresh = VerifySolid(case, directory)
                require({key: value for key, value in row.items() if key != "native_batch"} == fresh
                        and proof["archives"] == {arc["file"]: {
                            "sha256": arc["sha256"], "size_bytes": arc["size_bytes"]}
                            for arc in fresh["archives"]},
                        "retained annular native captures differ from controller custody")
                accepted[sample] = directory, fresh, job["result"], report_artifact["sha256"]
    require(set(accepted) == set(cases), "controller did not retain both frozen annular cases")
    return accepted


@contextmanager
def hold_catalogue(run):
    descriptor = lock(run / "Catalogue.lock")
    try:
        yield
    finally:
        close(descriptor)


def inspect_run(run, revision, collect):
    plan, obligations, cases = prepare(run / "AuthoringPlan.json", revision)
    app = obligations["application"]
    bracket = obligations["stock_bracket"]
    source_pins = ReadSolidPins(revision)
    with hold_catalogue(run):
        accepted = controller_cases(run, cases, source_pins)
        host_path = run / "SolidWorksHost.json"
        host = read(host_path)
        provenance = read(run / "AuthoringRun.json")
        require(provenance["plan_sha256"] == digest(plan)
                and provenance["runtime_pins"][str(host_path)] == digest(host),
                "annular plan or host details differ from controller custody")
        require(host["verification_mode"] == "fresh_process" and "routine_queue" not in host,
                "annular continuation requires the catalogue fresh-process host")
        for sample, (directory, source, _, _) in accepted.items():
            catalogue_measure(source, *cases[sample], bracket, app)
            if collect:
                require(not any((directory / f"{phase}-owner.json").exists() for phase in PHASES)
                        and not (directory / "P05" / RESTORED).exists(),
                        "annular continuation already has retained native evidence")
        if collect:
            with Path(host["executable"]).open("rb") as stream:
                require(file_digest(stream, "sha256").hexdigest() == app["image_sha256"],
                        "annular installed SOLIDWORKS image differs from the request")
            for directory, _, _, _ in accepted.values():
                for phase in PHASES:
                    ReadSolidPins(revision)
                    RunSolidPhase(directory / "ConfiguredCase.json", directory, host, phase)
            accepted = controller_cases(run, cases, source_pins)
        outcome = {}
        for sample, (directory, source, result_pin, report_pin) in accepted.items():
            facts = verification(directory, source, *cases[sample], bracket, app)
            facts.update(controller_result_sha256=result_pin, controller_report_sha256=report_pin)
            outcome[sample] = facts
    return {"schema": "kit.research.solidworks.annular-native-source-evidence.v1",
            "source_revision": revision, "catalogue_inputs_sha256": plan["inputs_sha256"],
            "native_version": app["build"], "samples": outcome, "kit_writer_evaluated": False}


def main():
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("action", choices=("packet", "collect", "verify"))
    parser.add_argument("--source-revision", required=True)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    checked_path = args.path.resolve(strict=True)
    if args.action == "packet":
        plan, obligations, cases = prepare(checked_path, args.source_revision)
        result = {"source_revision": args.source_revision, "plan_sha256": bytes_sha(checked_path.read_bytes()),
                  "inputs_sha256": plan["inputs_sha256"], "cases": sorted(cases),
                  "native_version": obligations["application"]["build"],
                  "native_image_sha256": obligations["application"]["image_sha256"],
                  "owned_phases": list(PHASES)}
    else:
        require(not checked_path.is_relative_to(ROOT), "annular receipts must stay outside the checkout")
        result = inspect_run(checked_path, args.source_revision, args.action == "collect")
    print(dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
