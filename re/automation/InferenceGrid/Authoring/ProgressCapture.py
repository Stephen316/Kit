# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import math
import sqlite3
import subprocess
import sys


SUPPORTED = {
    "P03": ("family:extrude:boss-base-extrude", {"width_mm", "height_mm", "depth_mm"}),
    "revolve-two-direction": ("family:revolve:two-direction-revolve", {"angle1_deg", "angle2_deg"}),
    "revolve-midplane": ("family:revolve:midplane-revolve", {"angle_deg"}),
    "extrude-two-direction": ("family:extrude:two-direction-extrude", {"depth1_mm", "depth2_mm"}),
    "extrude-thin": ("family:extrude:thin-extrude", {"length_mm", "depth_mm", "thickness_mm"}),
    "extrude-midplane": ("family:extrude:midplane-extrude", {"depth_mm"}),
    "extrude-offset-start": ("family:extrude:offset-start-extrude", {"offset_mm", "depth_mm"}),
    "fillet-constant": ("family:fillet:constant-radius-fillet", {"radius_mm"}),
}


def Write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def Read(path, expected=None):
    if path.resolve(strict=True) != path.absolute():
        raise ValueError(f"redirected capture input: {path.name}")
    raw = path.read_bytes()
    if expected is not None and sha256(raw).hexdigest() != expected:
        raise ValueError(f"capture input changed: {path.name}")
    return json.loads(raw)


def ValidateRequest(request):
    if not isinstance(request, dict) or not {"case", "discriminator", "snapshot"} <= request.keys():
        raise ValueError("capture requires a case, discriminator and guard snapshot")
    evidence = request["discriminator"]
    if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 1024:
        raise ValueError("capture requires a bounded experimental discriminator")
    pin = request["snapshot"]
    if not isinstance(pin, str) or len(pin) != 64 or set(pin) - set("0123456789abcdef"):
        raise ValueError("capture guard snapshot requires a SHA-256 pin")
    case = request["case"]
    if (not isinstance(case, dict) or not {"recipe", "parameters"} <= case.keys()
            or case.keys() - {"recipe", "parameters", "options"}):
        raise ValueError("capture accepts only an executable recipe, numeric parameters and reviewed options")
    recipe = case["recipe"]
    if recipe == "P04":
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        try:
            from P04CaptureRequest import ValidateP04Request
            return ValidateP04Request(request)
        finally:
            sys.path.pop(0)
    if not isinstance(recipe, str) or recipe not in SUPPORTED:
        raise ValueError("capture recipe is outside the reviewed discriminators")
    feature, controls = SUPPORTED[recipe]
    if request.get("feature", feature) != feature:
        raise ValueError("capture recipe and feature disagree")
    options = case.get("options", {})
    allowed = {"variant"} if recipe == "fillet-constant" else {"direction"} if recipe == "extrude-offset-start" else set()
    if recipe == "P03":
        allowed={"native_depth_name"}
        if not isinstance(options,dict) or options.get("native_depth_name") is not True:
            raise ValueError("blind controls require native depth naming")
    if not isinstance(options, dict) or options.keys() - allowed:
        raise ValueError("capture options are outside the reviewed discriminators")
    if "variant" in options and (not isinstance(options["variant"], str)
            or options["variant"] not in ("baseline", "tangent-chain-off")):
        raise ValueError("capture fillet variant must select tangent propagation on or off")
    if "direction" in options and (type(options["direction"]) is not int or options["direction"] not in (-1, 1)):
        raise ValueError("capture extrusion direction must be integer one or minus one")
    params = case["parameters"]
    if not isinstance(params, dict) or any(type(v) not in (int, float) or not math.isfinite(v) for v in params.values()):
        raise ValueError("capture requires finite numeric recipe parameters")
    if recipe.startswith("revolve-"):
        if not (controls | {"height_mm"}) <= params.keys() or params.keys() - (controls | {"height_mm", "inner_radius_mm", "outer_radius_mm"}):
            raise ValueError("revolve capture requires explicit angles and a non-square profile height")
        inner = params.get("inner_radius_mm", 10)
        outer = params.get("outer_radius_mm", 20)
        if any(math.isclose(params["height_mm"], length, rel_tol=1e-8, abs_tol=1e-8)
               for length in (inner, outer, outer - inner)):
            raise ValueError("revolve profile height duplicates an existing radial dimension")
    elif recipe == "P03":
        if params.keys()!=controls or min(params.values())<=0:
            raise ValueError("blind controls require positive width, height and depth")
    elif recipe == "extrude-thin":
        if params.keys() != controls or min(params.values()) <= 0:
            raise ValueError("thin extrusion requires positive length, depth and thickness only")
    elif recipe == "fillet-constant":
        if params.keys() != controls:
            raise ValueError("fillet capture requires an explicit radius only")
    elif not controls <= params.keys() or params.keys() - (controls | {"width_mm", "height_mm"}):
        raise ValueError("extrusion capture requires explicit depth or offset controls")
    return case, feature


def Guard(config, snapshot, feature, recipe):
    if (config.parent / "Stop.json").exists():
        raise ValueError("native capture stopped by the owner")
    state = Read(config.parent / "Status.json", snapshot)
    if (state["status"] not in ("settled", "failed") or state["pending_capture_batches"]
            or state["reason"] != "no eligible progress-qualified successor cohort"
            or state.get("adopted_supervisors") or not state["cohorts"]):
        raise ValueError("native owner boundary changed")
    policy = state.get("refill_evidence", {})
    if (recipe in policy.get("holds", {}) or recipe in policy.get("excluded", [])
            or any(feature in features for features in state.get("retained_feature_holds", {}).values())):
        raise ValueError(f"native scope remains held: {feature}")
    for entry in state["cohorts"]:
        ledger = Path(entry["run"]) / "Store/ledger.sqlite3"
        if ledger.resolve(strict=True) != ledger.absolute():
            raise ValueError("controller ledger path changed")
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            if db.execute("select 1 from attempts where ended is null limit 1").fetchone():
                raise ValueError("controller still owns a live attempt")
    return state


def CaseKey(case):
    values = {key: float(value) for key, value in case["parameters"].items()}
    options = case.get("options", {})
    return (
        case["recipe"], values, options.get("basis"), options.get("direction"),
        options.get("variant", "baseline"),
    )


def PreviouslyPlanned(state, normalized):
    key = CaseKey(normalized)
    for entry in state["cohorts"]:
        plan = Read(Path(entry["run"]) / "AuthoringPlan.json", entry["hashes"]["AuthoringPlan.json"])
        for sample in plan["samples"].values():
            if (sample["application"] == "solidworks" and sample["case"]["recipe"] == normalized["recipe"]
                    and CaseKey(sample["case"]) == key):
                raise ValueError("capture duplicates a retained or reserved catalogue case")


def Worktree(root, revision):
    def Git(*args):
        return subprocess.check_output(["git", "-C", root, *args])
    if (Git("rev-parse", "HEAD").decode("ascii").strip() != revision
            or Git("status", "--porcelain", "--untracked-files=all")):
        raise ValueError("capture worktree changed")


def ValidReport(report, folder, normalized):
    if "native_rejection" in report:
        raise ValueError(str(report["native_rejection"]))
    if (report["application"] != "solidworks" or report["verification_mode"] != "fresh_process"
            or report["case"] != normalized or not report["archives"] or not report["native_owners"]
            or not report["native_lifetimes"]):
        raise ValueError("native capture did not establish independent verification")
    for archive in report["archives"]:
        path = Path(archive["path"])
        if (path.resolve(strict=True) != path or not path.is_relative_to(folder / "Native")
                or path.name != archive["file"] or path.stat().st_size != archive["size_bytes"]
                or sha256(path.read_bytes()).hexdigest() != archive["sha256"]):
            raise ValueError("native archive differs from the accepted report")
    return report


def Run(config, folder, request, config_pin):
    settings = Read(config, config_pin)
    case, feature = ValidateRequest(request)
    root = Path(settings["capture_root"]).resolve(strict=True)
    revision = settings["capture_revision"]
    host_path = Path(settings["host"]).resolve(strict=True)
    host = Read(host_path, settings["host_sha256"])
    if host["verification_mode"] != "fresh_process" or not host.get("desktop_workers"):
        raise ValueError("capture requires the desktop oracle and an independent fresh reopen")
    Worktree(root, revision)

    sys.path[:0] = [str(root / "re/automation"), str(root / "src")]
    from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

    normalized = ValidateSolid(case)

    def Check():
        Read(config, config_pin)
        Read(host_path, settings["host_sha256"])
        return Guard(config, request["snapshot"], feature, case["recipe"])

    checked = Check()
    report_path = folder / "Report.json"
    if report_path.exists():
        admission = Read(folder / "Admission.json")
        if admission != Admit(case, request, normalized, revision, settings["host_sha256"]):
            raise ValueError("cached report has different admission")
        report = Read(report_path)
        return ValidReport(report, folder, normalized)
    PreviouslyPlanned(checked, normalized)

    for name in ("CrossedAngles", "CrossedProfile"):
        prior = config.parent.parent / "OperationCycle" / name / "Admission.json"
        if prior.exists() and CaseKey(ValidateSolid(Read(prior)["case"])) == CaseKey(normalized):
            raise ValueError("capture duplicates a prior crossed angle admission")

    claims = config.parent / "ProgressCapture"
    claims.mkdir(exist_ok=True)
    if claims.resolve(strict=True) != claims:
        raise ValueError("capture claim directory redirected")
    owner_path = claims / "Owner.sqlite3"
    if owner_path.exists() and owner_path.resolve(strict=True) != owner_path:
        raise ValueError("capture owner database redirected")
    with closing(sqlite3.connect(owner_path, timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        Check()
        if (folder / "Admission.json").exists() or (folder / "Native").exists():
            raise ValueError("capture directory already holds an attempted case")
        identity = sha256(json.dumps(CaseKey(normalized), sort_keys=True).encode()).hexdigest()
        admission = Admit(case, request, normalized, revision, settings["host_sha256"])
        with (claims / (identity + ".json")).open("x", encoding="utf-8") as claim:
            json.dump(dict(admission, folder=str(folder)), claim, sort_keys=True, allow_nan=False)
        Write(folder / "Admission.json", admission)
        reports = RunSolidBatch([case], folder / "Native", host, Revision=revision, WaitCheck=Check)
        Check()
        Worktree(root, revision)
        report, = reports
        valid = ValidReport(report, folder, normalized)
        Write(report_path, valid)
        return valid


def Admit(case, request, normalized, revision, host_pin):
    return dict(case=case, request=request, normalized=normalized, revision=revision, host_sha256=host_pin)


def Capture(config: Path, folder: Path, request: dict) -> dict:
    ValidateRequest(request)
    config = config.resolve(strict=True)
    folder = folder.resolve(strict=True)
    snapshot = sha256(config.read_bytes()).hexdigest()
    marker = folder / "ProgressCaptureRequest.json"
    if marker.exists():
        if Read(marker) != request:
            raise ValueError("capture request directory already belongs to another request")
    else:
        Write(marker, request)
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(Path(__file__).resolve()), str(config), str(folder), snapshot],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode:
        reason = result.stderr.strip().splitlines()
        raise ValueError(reason[-1] if reason else "native capture subprocess refused the case")
    return Read(folder / "Report.json")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-only":
        root = Path(__file__).resolve().parents[4]
        sys.path[:0] = [str(root / "re/automation"), str(root / "src")]
        from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

        case, feature = ValidateRequest(Read(Path(sys.argv[2])))
        print(json.dumps(dict(feature=feature, case=ValidateSolid(case)), sort_keys=True, allow_nan=False))
        sys.exit(0)
    config_path, output_path, config_sha256 = sys.argv[1:]
    directory = Path(output_path)
    Run(Path(config_path), directory, Read(directory / "ProgressCaptureRequest.json"), config_sha256)
