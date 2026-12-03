from decimal import Decimal, localcontext
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PI = Decimal("3.1415926535897932384626433832795028841971693993751058209749445923")


def expected(request, distance, density):
    with localcontext() as context:
        context.prec = 56
        x, y, radius = (request[key] for key in ("x_mm", "y_mm", "radius_mm"))
        mode = request["mode"]
        if mode == "symmetric_full":
            lower, upper = -distance / 2, distance / 2
        elif mode == "symmetric_half":
            lower, upper = -distance, distance
        elif mode == "reverse":
            lower, upper = -distance, Decimal(0)
        else:
            raise ValueError(f"Unknown independent mode {mode}")
        height = upper - lower
        volume = PI * radius * radius * height
        return {
            "bounds_mm": [[float(x - radius), float(y - radius), float(lower)],
                          [float(x + radius), float(y + radius), float(upper)]],
            "center_mm": [float(x), float(y), float((upper + lower) / 2)],
            "volume_mm3": float(volume),
            "area_mm2": float(2 * PI * radius * (radius + height)),
            "mass_kg": float(volume * density / 1000),
        }


def golden():
    plan = json.loads((ROOT / "Plan.json").read_bytes(), parse_float=Decimal, parse_int=Decimal)
    density = plan["material_control"]["density_kg_per_cm3"]
    return {
        row["case"]: {
            "baseline": expected(row["request"], row["request"]["distance_mm"], density),
            "edited": expected(row["request"], row["edit_mm"], density),
        }
        for row in plan["cases"]
    }


if __name__ == "__main__":
    print(json.dumps(golden(), indent=2, allow_nan=False, sort_keys=True))
