import argparse
from decimal import Decimal
from decimal import localcontext
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
PI = Decimal("3.1415926535897932384626433832795028841971693993751058209749445923")
ORACLE_CASES = "SwarmNativeModelOnlyLifecycle20261201"
CANDIDATES = "SwarmFusionPublicSpanEndpointNative20261201"
OBSERVER = "SwarmFusionSpanDistanceEditEvidence04/NativeRaw/MeasureStageNumeric.py"
RUNNER = ORACLE_CASES + "/PublicEndpointPaletteRunner"
LIFECYCLE = "SwarmNativeAcceptance20261201/re/Fusion/LocalOracle/CircularSpanLifecycle/PublicEndpointPaletteLifecycle.json"
PINS = {
    CANDIDATES + "/Plan.json": "b739e54853a51b47d6c9b8ffd0d2bdb7329cb36e0f265b97ec9d32ec7e6407e0",
    CANDIDATES + "/Golden.json": "0166ff48365126f9def094c3843e0b4ac6fc503cbb5d34f76177ec00b9dc9afa",
    ORACLE_CASES + "/PublicSpanEndpointNativePlan.json": "29afe1dc96811cff08fc22ba60758b8aacd792af04756461e9a22144f09907ac",
    OBSERVER: "6bfd1b45b20f03fdd0ff93df3a9c4c3abfcb24ab04d437b6deeec3e0dc511b98",
    RUNNER + "/ModelStage.py": "ded53a6c2e7422c4216ca7557eae2f281160723cb19601296b888932eab21ad6",
    RUNNER + "/RunModelOracle.py": "8fd61033090d0bbc0ac050fb658f13b5f47d83bfc7274163e5b319a2e3b689b4",
    LIFECYCLE: "0cf7a48c6053c80f21e66ff9bb92207c3495273de9b00bd8390ed27efd22b792",
}
BOUNDS_NAMES = ("min_x", "min_y", "min_z", "max_x", "max_y", "max_z")


def sha(payload):
    return sha256(payload).hexdigest()


def read_pin(root, relative, digest):
    payload = (root / relative).read_bytes()
    if sha(payload) != digest:
        raise ValueError(f"{relative} does not match its pinned sha256")
    return payload


def invocation(methods, exe, task):
    bind = ("\nfrom NativeAcceptance.ProcessState import Executable\n"
            f"assert sha256(Path(Executable()).read_bytes()).hexdigest()=={exe!r}\n"
            "from ctypes import WinDLL, byref, wintypes\n"
            "kernel = WinDLL('kernel32', use_last_error=True)\n"
            "kernel.GetCurrentProcess.restype = wintypes.HANDLE\n"
            "kernel.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (wintypes.LPFILETIME,) * 4\n"
            "times = [wintypes.FILETIME() for _ in range(4)]\n"
            "assert kernel.GetProcessTimes(kernel.GetCurrentProcess(), *(byref(value) for value in times))\n"
            f"result=run_owned_stage(app,work,json.loads({json.dumps(task,allow_nan=False)!r}))\n"
            "result['process_creation_filetime']=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime\n")
    return (methods + bind).encode()


def encoded_distance(text):
    return Decimal.from_float(float(text.removesuffix(" mm")) * 0.1)


def model_values(case, along, against):
    x, y = (Decimal.from_float(value / 10) for value in case["center_mm"])
    radius = Decimal.from_float(case["radius_mm"] / 10)
    lower = -encoded_distance(against)
    upper = encoded_distance(along)
    height = upper - lower
    volume = PI * radius * radius * height
    density = Decimal(str(case["material"]["density_kg_per_m3"])) / 10**6
    return {
        "volume_cm3": volume,
        "area_cm2": 2 * PI * radius * (height + radius),
        "density_kg_per_cm3": density,
        "mass_kg": volume * density,
        "center_cm": (x, y, (lower + upper) / 2),
        "bounds_cm": (x - radius, y - radius, lower, x + radius, y + radius, upper),
    }


def decimal_map(values):
    return {key: [str(part) for part in value] if isinstance(value, tuple) else str(value)
            for key, value in values.items()}


def model_error(body, goal):
    result = {}
    for prop in ("volume_cm3", "area_cm2", "density_kg_per_cm3", "mass_kg"):
        target = goal[prop]
        result[prop + "_relative"] = abs(Decimal.from_float(body[prop]) - target) / target
    actual_mass = Decimal.from_float(body["mass_kg"])
    native_product = Decimal.from_float(body["volume_cm3"]) * Decimal.from_float(body["density_kg_per_cm3"])
    result["mass_volume_density_closure_relative"] = abs(actual_mass - native_product) / native_product
    for axis, value, target in zip("xyz", body["center_cm"], goal["center_cm"], strict=True):
        result[f"center_{axis}_abs_cm"] = abs(Decimal.from_float(value) - target)
    for name, value, target in zip(BOUNDS_NAMES, body["min_cm"] + body["max_cm"], goal["bounds_cm"], strict=True):
        result[f"bounds_{name}_abs_cm"] = abs(Decimal.from_float(value) - target)
    return result


def phase_values(path, root, method, summary):
    raw = read_pin(root, path + "/NativeStage.json", summary["raw_stage_sha256"])
    dispatch_raw = read_pin(root, path + "/Dispatch.json", summary["dispatch_sha256"])
    dispatch = json.loads(dispatch_raw)
    task_raw = read_pin(root, path + "/Task.json", dispatch["task_sha256"])
    actual = sha(invocation(method, dispatch["fusion_executable_sha256"], json.loads(task_raw)))
    if actual != dispatch["invocation_sha256"]:
        raise ValueError(f"{path} does not match the retained observer invocation")
    return json.loads(raw), {
        "raw_sha256": sha(raw),
        "dispatch_sha256": sha(dispatch_raw),
        "task_sha256": sha(task_raw),
        "invocation_sha256": actual,
        "artifact_directory": path,
    }


def state_name(phase, state):
    if state == "edited" or phase.endswith("ReopenEdited"):
        return "d1_edited" if phase.startswith("Probe1") else "d3_edited"
    return "baseline"


def check_caps(observation, goal):
    seen = observation["literal_measurement"]["actual"]["cap_cm"]
    bounds = goal["bounds_cm"]
    expected = [float(bounds[2]).hex(), float(bounds[5]).hex()]
    raw_checks = observation["literal_measurement"]["checks"]
    if not (raw_checks["driver_cm_exact"] and raw_checks["driver_expression_exact"]):
        raise ValueError("archive driver facts differ")
    for role in ("planar_face_origins", "rim_curve_centers", "seam_vertex_positions"):
        if seen[role] != expected:
            raise ValueError(f"exact native {role} differ")
    if seen["body_bounds"] == expected:
        return None
    return {"actual": seen["body_bounds"], "expected_true_cap": expected}


def verify_drivers(observation, texts):
    params = {part["name"]: part for part in observation["parameters"]}
    values = observation["literal_measurement"]["actual"]
    for role, expected in zip(("d1", "d3"), texts, strict=True):
        target = float(encoded_distance(expected)).hex()
        if params[role]["expression"] != expected or params[role]["value"].hex() != target:
            raise ValueError(f"raw {role} differs from independently derived model")
        if values["driver_cm"][role] != target or values["driver_expression"][role] != expected:
            raise ValueError(f"observed {role} exact witness disagrees with raw parameter")


def case_report(root, inputs, methods, lifecycle, golden, build):
    name = inputs["case"]
    along = inputs["along_expression"]
    against = inputs["against_expression"]
    expressions = {
        "baseline": (along, against),
        "d1_edited": (inputs["probes"]["d1"], against),
        "d3_edited": (along, inputs["probes"]["d3"]),
    }
    models = {state: model_values(inputs, *texts) for state, texts in expressions.items()}
    for key, model in models.items():
        bounds = model["bounds_cm"]
        if [float(bounds[2]).hex(), float(bounds[5]).hex()] != golden[key]["exact_native_caps_cm"]:
            raise ValueError(f"{name} {key} disagrees with frozen cap expectations")
    for suffix, key in ((".f3d", "candidate_sha256"), (".json", "neutral_source_sha256")):
        read_pin(root, f"{CANDIDATES}/{name}{suffix}", lifecycle[key])
    stages = {}
    maxima = {}
    signatures = set()
    for stage in lifecycle["ordered_native_stages"]:
        phase = stage["phase"]
        relative = f"{ORACLE_CASES}/PublicEndpoint{name}/{phase}"
        payload, info = phase_values(relative, root, methods, stage)
        if payload["status"] != "passed" or payload["application_build"] != build or payload["case"] != name:
            raise ValueError(f"{relative} is not the pinned successful diagnostic capture")
        stage_results = {}
        for state, observation in payload["observations"].items():
            category = state_name(phase, state)
            goal = models[category]
            body, = observation["bodies"]
            if body["solid"] is not True:
                raise ValueError("retained observation has no solid")
            verify_drivers(observation, expressions[category])
            errors = model_error(body, goal)
            for key, value in errors.items():
                maxima[key] = max(maxima.get(key, Decimal(0)), value)
            if category == "baseline":
                signatures.add(tuple(body[key].hex() for key in
                                     ("volume_cm3", "area_cm2", "mass_kg", "density_kg_per_cm3"))
                               + tuple(value.hex() for value in body["center_cm"]))
            stage_results[state] = {
                "model_state": category,
                "errors": {key: format(value, ".8E") if value else "0" for key, value in errors.items()},
                "api_aabb_z_difference": check_caps(observation, goal),
            }
        stages[phase] = {**info, "observations": stage_results}
    return {
        "candidate_sha256": lifecycle["candidate_sha256"],
        "neutral_source_sha256": lifecycle["neutral_source_sha256"],
        "held_out": inputs["held_out"],
        "expected_native_units": {key: decimal_map(value) for key, value in models.items()},
        "exact_baseline_metric_fingerprints": len(signatures),
        "maxima": {key: format(value, ".8E") if value else "0" for key, value in maxima.items()},
        "stages": stages,
    }


def audit(root):
    data = {name: read_pin(root, name, pin) for name, pin in PINS.items()}
    methods = "\n".join((root / name).read_text(encoding="utf-8-sig")
                        for name in (OBSERVER, RUNNER + "/ModelStage.py"))
    call = "body.getPhysicalProperties(adsk.fusion.CalculationAccuracy.VeryHighCalculationAccuracy)"
    if call not in methods:
        raise ValueError("observer accuracy request missing")
    plan = json.loads(data[CANDIDATES + "/Plan.json"])
    lifecycle = json.loads(data[LIFECYCLE])
    golden = json.loads(data[CANDIDATES + "/Golden.json"])
    with localcontext() as context:
        context.prec = 55
        cases = {case["case"]: case_report(
            root, case, methods, lifecycle["cases"][case["case"]], golden[case["case"]], lifecycle["fusion_build"],
        ) for case in plan["cases"]}
    if any(len(case["stages"]) != 8 for case in cases.values()):
        raise ValueError("incomplete endpoint lifecycle")
    initial = tuple(obs for report in cases.values() for stage in report["stages"].values()
                    for obs in stage["observations"].values())
    if len(initial) != 44:
        raise ValueError("incomplete endpoint observation inventory")
    return {
        "observation_count": len(initial),
        "aabb_z_difference_count": sum(obs["api_aabb_z_difference"] is not None for obs in initial),
        "audit_source_revision": "fae2634aef30bc3c62966732256df93577c7f6c2",
        "build": lifecycle["fusion_build"],
        "observer_requests": call,
        "accuracy_return_value_recorded": False,
        "input_sha256": PINS,
        "no_new_native_acceptance": True,
        "cases": cases,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay retained endpoint metric evidence without running Fusion.")
    parser.add_argument("--evidence-root", type=Path, required=True)
    parsed = parser.parse_args()
    rendered = json.dumps(audit(parsed.evidence_root.resolve()), indent=2, allow_nan=False, sort_keys=True)
    sys.stdout.buffer.write((rendered + "\n").encode())
