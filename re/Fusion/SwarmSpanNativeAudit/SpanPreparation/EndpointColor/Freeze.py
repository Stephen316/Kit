import argparse
from decimal import Decimal
import json
from pathlib import Path
from struct import pack, unpack
import sys


ROOT = Path(__file__).resolve().parent
PLAN = ROOT / "Plan.json"
sys.path.insert(0, str(ROOT.parent))
from ByteColor.Freeze import canonical, digest, freeze_model, select_runtime
from Expectations import expected


def existing(packets):
    results = {}
    for folder in packets:
        intake = folder / "IntakeModels.json"
        report = json.loads(intake.read_bytes())
        for case in report["cases"]:
            value = digest(folder / case["file"])
            assert value == case.get("source_sha256", case.get("sha256"))
            assert case["case"] not in results
            results[case["case"]] = value
    return results


def variants(ideal):
    along, against = ideal["along_expression"], ideal["against_expression"]
    return {
        "baseline": expected(ideal, along, against),
        "d1_edited": expected(ideal, ideal["probes"]["d1"], against),
        "d3_edited": expected(ideal, along, ideal["probes"]["d3"]),
        "restore_requires_exact_baseline": True,
    }


def run(args):
    plan = json.loads(PLAN.read_bytes())
    analytic = json.loads(PLAN.read_bytes(), parse_float=Decimal, parse_int=Decimal)
    select_runtime(args.sdk, plan["sdk_revision"])
    earlier = existing(args.previous)
    args.output.mkdir()
    golden, cases = {}, []
    for row, ideal in zip(plan["cases"], analytic["cases"], strict=True):
        palette = row["material"]["rgba_bytes"]
        assert palette[-1] == 255 and set(palette[:3]) == {0, 255}
        assert all(channel / 255 == unpack("<f", pack("<f", channel / 255))[0] for channel in palette)
        shapes = variants(ideal)
        result = freeze_model(row, shapes["baseline"], args.output)
        result.update(
            expected_effective_appearance_bytes=palette,
            expected_opaque_albedo_colorproperty_bytes=palette,
            expected_opacity_byte=255,
            expected_saved_finish=plan["expected_native_finish"],
        )
        cases.append(result)
        golden[row["case"]] = shapes
    target = args.output / "Golden.json"
    target.write_bytes(canonical(golden))
    assert existing(args.previous) == earlier and not list(args.output.glob("*.f3d"))
    return {"plan_sha256": digest(PLAN), "expectations_sha256": digest(target),
            "sdk_revision": plan["sdk_revision"], "cases": cases, "earlier_model_sha256": earlier,
            "vendor_loadable": False, "application_usable": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Freeze endpoint palette neutral models without creating Fusion archives.")
    for name in ("sdk", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--previous", action="append", type=lambda value: Path(value).resolve(), required=True)
    args = parser.parse_args()
    result = canonical(run(args))
    (args.output / "IntakeModels.json").write_bytes(result)
    sys.stdout.buffer.write(result)
