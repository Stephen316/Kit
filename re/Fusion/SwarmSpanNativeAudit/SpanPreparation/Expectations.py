from decimal import Decimal, localcontext
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PI = Decimal("3.1415926535897932384626433832795028841971693993751058209749445923")


def expected(request, along_expression, against_expression):
    with localcontext() as context:
        context.prec = 55
        x, y = map(Decimal, request["center_mm"])
        radius = Decimal(request["radius_mm"])
        density = Decimal(request["material"]["density_kg_per_m3"])
        along_literal, against_literal = (value.removesuffix(" mm") for value in (along_expression, against_expression))
        along = Decimal(along_literal)
        against = Decimal(against_literal)
        along_cm = float(along_literal) * 0.1
        against_cm = float(against_literal) * 0.1
        height = along + against
        volume = PI * radius**2 * height
        return {
            "exact_native_caps_cm": [(-against_cm).hex(), along_cm.hex()],
            "exact_projected_caps_mm": [(-(against_cm * 10)).hex(), (along_cm * 10).hex()],
            "exact_projected_drivers_mm": {"d1": (along_cm * 10).hex(), "d3": (against_cm * 10).hex()},
            "expected_expression": {"d1": along_expression, "d2": "0.0 deg",
                                    "d3": against_expression, "d4": "0.0 deg"},
            "analytic_bounds_mm": [[float(x - radius), float(y - radius), -float(against)],
                                   [float(x + radius), float(y + radius), float(along)]],
            "analytic_center_mm": [float(x), float(y), float((along - against) / 2)],
            "volume_mm3": float(volume),
            "area_mm2": float(2 * PI * radius * (height + radius)),
            "mass_kg": float(volume * density / Decimal(10**9)),
        }


def calculate():
    plan = json.loads((ROOT / "Plan.json").read_bytes(), parse_float=Decimal, parse_int=Decimal)
    result = {}
    for request in plan["cases"]:
        along = request["along_expression"]
        against = request["against_expression"]
        result[request["case"]] = {
            "baseline": expected(request, along, against),
            "along_edited": expected(request, request["probes"]["d1"], against),
            "against_edited": expected(request, along, request["probes"]["d3"]),
            "restore_requires_exact_baseline": True,
        }
    return result


if __name__ == "__main__":
    print(json.dumps(calculate(), indent=2, allow_nan=False, sort_keys=True))
