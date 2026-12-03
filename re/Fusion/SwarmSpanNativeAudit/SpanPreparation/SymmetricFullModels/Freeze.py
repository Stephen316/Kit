"""Reproduce neutral full-span inputs from the previously frozen research cases."""

import argparse
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "SymmetricHalfModels"))
from Freeze import json_bytes, symmetric


OLD_PINS = {
    "Plan.json": "5a0dc9e08a66b7d2087d07391917dcc14ecc2386cda1dabffca810b3dc5ada64",
    "SymmetricEvidence.json": "346d4e7ea00330f1d4de176a5476c171f7672f0d1fa2c4bd47141c8a9a3d3d44",
}


def freeze(args):
    sys.path.insert(0, str(args.sdk / "src"))
    import convert
    from interchange import CadDocument

    assert Path(convert.__file__).resolve().is_relative_to(args.sdk / "src")
    old = {}
    for name, pin in OLD_PINS.items():
        value = (ROOT.parents[1] / "ModelOnly" / name).read_bytes()
        assert sha256(value).hexdigest() == pin
        old[name] = json.loads(value)
    args.output.mkdir()
    result = {}
    for case in ("FullDiscovery", "FullFractional"):
        row, = (value for value in old["Plan.json"]["cases"] if value["case"] == case)
        evidence, = (value for value in old["SymmetricEvidence.json"]["cases"] if value["case"] == case)
        request = row["request"]
        total = Decimal(str(request["distance_mm"]))
        half = total / 2
        material = old["Plan.json"]["material_control"]
        baseline = symmetric({
            "title": request["title"], "sketch_name": "Circle sketch",
            "feature_name": "Circular symmetric extrusion", "body_name": "Authored Cylinder",
            "center_mm": [request["x_mm"], request["y_mm"]], "radius_mm": request["radius_mm"],
            "along_expression": f"{half} mm",
            "material": {"name": material["physical_name"],
                         "density_kg_per_m3": material["density_kg_per_cm3"] * 1_000_000,
                         "rgba": material["rgba"]},
        })
        along, taper = baseline.parameters
        reference, extrusion = baseline.feature_timeline
        value_cm = float(total) * 0.1
        stations = [(-value_cm / 2).hex(), (value_cm / 2).hex()]
        projected = value_cm * 10
        assert float(evidence["physical_metrics"]["AlongDistance"]["expected"]) == float(total)
        assert float(evidence["physical_metrics"]["bounds_0_2"]["expected"]) == -float(half)
        assert float(evidence["physical_metrics"]["bounds_1_2"]["expected"]) == float(half)
        assert along.expression is not None
        doc = replace(
            baseline, parameters=(
                replace(along, expression=replace(along.expression, source=f"{total} mm"),
                        value=replace(along.value, value=projected)),
                taper,
            ),
            feature_timeline=(reference, replace(
                extrusion, definition=replace(extrusion.definition, SideMode="symmetric_full")
            )),
        )
        doc.AssertValid()
        path = args.output / f"{case}.json"
        path.write_bytes((doc.to_json() + "\n").encode())
        assert CadDocument.read_json(path) == doc
        result[case] = {
            "source_sha256": sha256(path.read_bytes()).hexdigest(),
            "held_out_geometry": row["held_out"],
            "baseline": {"exact_native_caps_cm": stations},
        }
    return {"research_input_sha256": OLD_PINS, "candidate_generated": False,
            "native_publication_qualified": False, "cases": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("sdk", "output"):
        parser.add_argument("--" + argument, type=lambda value: Path(value).resolve(), required=True)
    args = parser.parse_args()
    (args.output / "Golden.json").write_bytes(json_bytes(freeze(args)))
