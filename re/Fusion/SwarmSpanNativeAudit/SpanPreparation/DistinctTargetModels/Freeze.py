"""Freeze distinct target-mode neutral inputs with independent native geometry expectations."""

import argparse
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
PLAN = ROOT / "Plan.json"
sys.path.insert(0, str(ROOT.parent))
from ByteColor.Freeze import canonical, digest, freeze_model, select_runtime
from EndpointColor.Freeze import existing, variants


def exact_carriers(request, values):
    x_mm, y_mm = map(float, request["center_mm"])
    radius_mm = float(request["radius_mm"])
    x, y, radius = x_mm / 10, y_mm / 10, radius_mm / 10
    lower, upper = [float.fromhex(value) for value in values["exact_native_caps_cm"]]
    return {
        "bounding_box_native_cm_hex": [
            [value.hex() for value in (x - radius, y - radius, lower)],
            [value.hex() for value in (x + radius, y + radius, upper)],
        ],
        "cap_plane_origins_cm_hex": [[x.hex(), y.hex(), z.hex()] for z in (lower, upper)],
        "rim_centers_cm_hex": [[x.hex(), y.hex(), z.hex()] for z in (lower, upper)],
        "rim_radius_cm_hex": radius.hex(),
        "planar_profile_and_sketch_datum_cm_hex": (0.0).hex(),
        "seam_point_carriers_cm_hex": [
            [((x_mm - radius_mm) / 10).hex(), y.hex(), z.hex()] for z in (lower, upper)
        ],
    }


def run(args):
    plan = json.loads(PLAN.read_bytes())
    inputs = json.loads(PLAN.read_bytes(), parse_float=Decimal, parse_int=Decimal)
    revision = subprocess.check_output(["git", "-C", str(args.sdk), "rev-parse", "HEAD"], text=True).strip()
    subprocess.run(
        ["git", "-C", str(args.sdk), "diff", "--quiet", plan["sdk_revision"], revision, "--", "src/convert", "src/interchange"],
        check=True,
    )
    select_runtime(args.sdk, revision)
    preserved = existing(args.previous)
    args.output.mkdir()
    cases, golden = [], {}
    for row, ideal in zip(plan["cases"], inputs["cases"], strict=True):
        palette = row["material"]["rgba_bytes"]
        assert palette[-1] == 255 and set(palette[:3]) == {0, 255}
        shapes = variants(ideal)
        for state in ("baseline", "d1_edited", "d3_edited"):
            shapes[state].update(exact_carriers(row, shapes[state]))
        for state in ("d1_edited", "d3_edited"):
            assert shapes[state]["rim_radius_cm_hex"] == shapes["baseline"]["rim_radius_cm_hex"]
            fixed_index = 0 if state == "d1_edited" else 1
            for key in ("cap_plane_origins_cm_hex", "rim_centers_cm_hex", "seam_point_carriers_cm_hex"):
                assert shapes[state][key][fixed_index] == shapes["baseline"][key][fixed_index]
        frozen = freeze_model(row, shapes["baseline"], args.output)
        target = {
            "mode": plan["target_mode"],
            "body_and_face_appearance_source": 1,
            "independently_authored_control_requires_same_active_finish": True,
            "active_rgba_bytes": palette,
            "exact_live_effective_and_opaque_property_rgba_bytes": palette,
            "intrinsic_rgba_bytes": plan["target_derived_intrinsic_rgba_bytes"],
            "intrinsic_distinct_from_body_visual": True,
            "target_derived_finish_defaults": plan["default_finish"],
            "source_inheritance_intent": None,
        }
        cases.append({**frozen, "prospective_target": target})
        golden[row["case"]] = shapes
    expected = args.output / "Golden.json"
    expected.write_bytes(canonical(golden))
    assert existing(args.previous) == preserved and not list(args.output.glob("*.f3d"))
    return {
        "plan_sha256": digest(PLAN),
        "expectations_sha256": digest(expected),
        "model_validation_sdk_revision": plan["sdk_revision"],
        "validation_checkout_revision": revision,
        "native_application_build": plan["native_build"],
        "producer_revision": None,
        "known_prior_model_sha256": preserved,
        "cases": cases,
        "vendor_loadable": False,
        "application_usable": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sdk", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--previous", action="append", type=lambda value: Path(value).resolve(), required=True)
    args = parser.parse_args()
    result = canonical(run(args))
    (args.output / "IntakeModels.json").write_bytes(result)
    sys.stdout.buffer.write(result)
