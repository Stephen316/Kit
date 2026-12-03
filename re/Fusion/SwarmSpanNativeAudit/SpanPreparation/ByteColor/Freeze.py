import argparse
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
PLAN = ROOT / "Plan.json"
sys.path.insert(0, str(ROOT.parent))
from Expectations import expected
from Model import make_model


def canonical(value):
    return (json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def normalized(bytes_rgba):
    assert len(bytes_rgba) == 4 and bytes_rgba[-1] == 255
    result = []
    for channel in bytes_rgba:
        assert type(channel) is int and 0 <= channel <= 255
        mapped = channel / 255
        assert mapped == float(Fraction(channel, 255)) and round(mapped * 255) == channel
        result.append(mapped)
    return tuple(result)


def preserved(previous):
    old = json.loads((previous / "IntakeModels.json").read_bytes())
    report = {}
    for row in old["cases"]:
        actual = digest(previous / row["file"])
        assert actual == row["sha256"]
        channels = row["material"]["rgba"]
        closest = [round(channel * 255) for channel in channels]
        assert any(byte / 255 != value for byte, value in zip(closest, channels, strict=True))
        report[row["case"]] = {"source_sha256": actual, "portable_rgba": channels,
                               "byte_exact": False}
    return report


def select_runtime(sdk, revision):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(sdk), *args], text=True).strip()

    assert git("rev-parse", "HEAD") == revision, "verification SDK is not at the requested revision"
    assert not git("status", "--porcelain", "--", "src/convert", "src/interchange"), "SDK sources changed"
    sys.path.insert(0, str(sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(sdk / "src")


def freeze_model(case, exact, output):
    from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
    from interchange.document.Models.DocumentModel import CadDocument

    row = deepcopy(case)
    material = row["material"]
    byte_rgba = material.pop("rgba_bytes")
    rgba = normalized(byte_rgba)
    material["rgba"] = list(rgba)
    name = case["case"]
    filename = name + ".json"
    destination = output / filename
    document = make_model(row)
    destination.write_bytes((document.to_json() + "\n").encode())
    restored = CadDocument.read_json(destination)
    assert restored == document and restored.materials[0].ColorValue == rgba
    assert restored.bodies[0].material_id == restored.materials[0].id
    admitted = ReadSpanSpec(restored)
    tint = admitted.Material.Color
    assert (tint.RedValue, tint.GreenValue, tint.BlueValue, tint.AlphaValue) == rgba
    assert admitted.Material.NameValue == material["name"]
    assert admitted.Material.Density == material["density_kg_per_m3"]
    assert [value.name for value in restored.parameters] == ["d1", "d2", "d3", "d4"]
    for driver in restored.parameters:
        assert driver.owner_id == restored.feature_timeline[-1].id
        assert driver.expression.source == exact["expected_expression"][driver.name]
        if driver.name in exact["exact_projected_drivers_mm"]:
            assert driver.value.value.hex() == exact["exact_projected_drivers_mm"][driver.name]
    return {"case": name, "held_out": case["held_out"], "file": filename, "source_sha256": digest(destination),
            "admitted_neutral_model": True, "rgba_bytes": byte_rgba,
            "portable_rgba": rgba, "portable_rgba_binary64": [value.hex() for value in rgba],
            "material_name": material["name"], "density_kg_per_m3": material["density_kg_per_m3"],
            "native_candidate_generated": False}


def run(args):
    select_runtime(args.sdk, args.sdk_revision)
    previous = preserved(args.previous)
    plan = json.loads(PLAN.read_bytes())
    analytic = json.loads(PLAN.read_bytes(), parse_float=Decimal, parse_int=Decimal)
    args.output.mkdir()
    golden = {}
    cases = []
    for request, ideal in zip(plan["cases"], analytic["cases"], strict=True):
        along, against = ideal["along_expression"], ideal["against_expression"]
        exact = {
            "baseline": expected(ideal, along, against),
            "d1_edited": expected(ideal, ideal["probes"]["d1"], against),
            "d3_edited": expected(ideal, along, ideal["probes"]["d3"]),
            "restore_requires_exact_baseline": True,
            "independent_geometry_and_material_peer_required": True,
        }
        cases.append(freeze_model(request, exact["baseline"], args.output))
        golden[request["case"]] = exact
    golden_path = args.output / "Golden.json"
    golden_path.write_bytes(canonical(golden))
    assert preserved(args.previous) == previous
    assert not list(args.output.glob("*.f3d"))
    return {"plan_sha256": digest(PLAN), "expectations_sha256": digest(golden_path),
            "sdk_revision": args.sdk_revision, "cases": cases, "earlier_controls": previous,
            "vendor_loadable": False, "application_usable": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Freeze byte-aligned neutral color contrast models only.")
    for name in ("sdk", "previous", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--sdk-revision", required=True)
    args = parser.parse_args()
    result = canonical(run(args))
    (args.output / "IntakeModels.json").write_bytes(result)
    sys.stdout.buffer.write(result)
