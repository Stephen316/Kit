"""Freeze independent symmetric half neutral graphs and exact analytic expectations."""

import argparse
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from Expectations import expected
from Model import make_model


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def symmetric(request):
    base = make_model({**request, "against_expression": request["along_expression"]})
    reference, extrusion = base.feature_timeline
    along, taper, *_ = base.parameters
    definition = replace(
        extrusion.definition, SideMode="symmetric_half", AgainstParameterId=None,
        SecondTaperId=taper.id,
    )
    controlled = replace(extrusion, parameter_ids=(along.id, taper.id), definition=definition)
    result = replace(base, parameters=(along, taper), feature_timeline=(reference, controlled))
    result.AssertValid()
    return result


def observations(request, literal):
    result = expected(request, literal, literal)
    del result["exact_projected_drivers_mm"]["d3"]
    del result["expected_expression"]["d3"], result["expected_expression"]["d4"]
    return result


def freeze(args):
    sdk_revision = subprocess.check_output(["git", "-C", str(args.sdk), "rev-parse", "HEAD"], text=True).strip()
    assert sdk_revision == args.sdk_revision
    sys.path.insert(0, str(args.sdk / "src"))
    import convert
    from interchange import CadDocument

    assert Path(convert.__file__).resolve().is_relative_to(args.sdk / "src")
    plan = (ROOT / "Plan.json").read_bytes()
    cases = json.loads(plan)["cases"]
    exact = json.loads(plan, parse_float=Decimal, parse_int=Decimal)["cases"]
    args.output.mkdir()
    results = {}
    for row, ideal in zip(cases, exact, strict=True):
        source = symmetric(row)
        name = row["case"]
        path = args.output / f"{name}.json"
        baseline = observations(ideal, row["along_expression"])
        edited = observations(ideal, row["edit_expression"])
        half = float(row["along_expression"].removesuffix(" mm"))
        assert half * 0.1 != half / 10
        path.write_bytes((source.to_json() + "\n").encode())
        assert CadDocument.read_json(path) == source
        results[name] = {
            "source_sha256": sha256(path.read_bytes()).hexdigest(),
            "held_out_geometry": row["held_out"],
            "baseline": baseline, "d1_edited": edited, "restore": "baseline",
            "topology": {"solid": 1, "faces": 3, "edges": 2, "vertices": 2},
            "history": {
                "mode": "symmetric_half",
                "sketch_name": row["sketch_name"],
                "extrusion_name": row["feature_name"],
                "result_body_name": row["body_name"],
                "owned_driver_names_in_order": ["d1", "d2"],
                "along": "d1", "taper": "d2", "second_taper": "d2",
                "against": None, "start_offset": None,
                "feature_order": ["sketch", "new_body"],
            },
        }
    return {
        "baseline_sdk_revision": sdk_revision, "plan_sha256": sha256(plan).hexdigest(),
        "candidate_generated": False, "native_publication_qualified": False, "cases": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("sdk", "output"):
        parser.add_argument("--" + argument, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--sdk-revision", required=True)
    args = parser.parse_args()
    result = json_bytes(freeze(args))
    (args.output / "Golden.json").write_bytes(result)
    sys.stdout.buffer.write(result)
