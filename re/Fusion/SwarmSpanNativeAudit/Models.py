from copy import deepcopy
from math import isclose, isfinite, pi
import re

from Custody import require


def near(actual, expected, message, absolute=1e-8, relative=1e-8):
    require(type(actual) in (float, int) and isfinite(actual)
            and isclose(actual, expected, abs_tol=absolute, rel_tol=relative),
            f"{message}: read {actual!r}, expected {expected!r}")


def compare(actual, expected, label):
    if isinstance(expected, dict):
        require(isinstance(actual, dict), f"{label}: expected object")
        for key, value in expected.items():
            require(key in actual, f"{label}/{key}: missing observation")
            compare(actual[key], value, f"{label}/{key}")
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected),
                f"{label}: wrong observation count")
        for index, (seen, wanted) in enumerate(zip(actual, expected, strict=True)):
            compare(seen, wanted, f"{label}/{index}")
    elif type(expected) is float:
        near(actual, expected, label)
    else:
        require(type(actual) is type(expected) and actual == expected,
                f"{label}: read {actual!r}, expected {expected!r}")


def indexed(rows, key):
    result = {row[key]: row for row in rows}
    require(len(result) == len(rows), f"duplicate {key}")
    return result


def normalize_expression(text):
    negative = re.fullmatch(r"-\(\s*(.*?)\s*\)", text)
    return "-" + negative.group(1) if negative is not None else text


def cylinder(source, expected, mode):
    rows = indexed(expected["parameters"], "role")
    along = rows["AlongDistance"]["value"]
    if mode == "one_sided":
        low, high = sorted((0.0, along))
    elif mode == "symmetric_full":
        low, high = -along / 2, along / 2
    elif mode == "symmetric_half":
        low, high = -along, along
    elif mode == "two_sided":
        low, high = -rows["AgainstDistance"]["value"], along
    else:
        raise ValueError(f"unsupported span mode: {mode}")
    height = high - low
    (source_body,) = source["bodies"]
    minimum = [*source_body["min_cm"][:2], low]
    maximum = [*source_body["max_cm"][:2], high]
    radius = (maximum[0] - minimum[0]) / 2
    near(maximum[1] - minimum[1], 2 * radius, "source cylinder width and depth")
    require(radius > 0 and height > 0, "source radius or intended height is zero")
    return {"name": source_body["name"], "solid": True, "min_cm": minimum, "max_cm": maximum,
            "center_cm": [(left + right) / 2 for left, right in zip(minimum, maximum, strict=True)],
            "area_cm2": 2 * pi * radius * (height + radius), "volume_cm3": pi * radius**2 * height,
            "faces": 3, "edges": 2, "vertices": 2, "surface_types": [0, 0, 1]}


def validate_request(case, generation, source, expected):
    require(case["mode"] == generation["mode"] == source["side_mode"], "span mode differs")
    native = source["observed"]
    actual = indexed(expected["parameters"], "role")
    original = indexed(native["parameters"], "role")
    require(set(actual) == set(original), "driver inventory changed")
    role = {"along": "AlongDistance", "against": "AgainstDistance"}[generation["role"]]
    near(actual[role]["value"], generation["new_mm"] / 10, "requested native driver")
    for other in original.keys() - {role}:
        compare(actual[other], original[other], f"original parameter {other}")
    compare(expected["timeline"], native["timeline"], "timeline inventory")
    compare(expected["profiles"], native["profiles"], "profile inventory")
    compare(expected["bodies"], [cylinder(native, expected, case["mode"])], "baseline cylinder")
    probe_roles = indexed(case["independent_probes"], "role")
    require(set(probe_roles) == set(original) & {"AlongDistance", "AgainstDistance"},
            "independent probes do not cover every distance driver")
    edited = []
    for probe in case["independent_probes"]:
        base = actual[probe["role"]]
        restore, edit = probe["restore"], probe["edit"]
        require(base["name"] == probe["parameter_name"] and base["expression"] == restore["expression"],
                "restore parameter identity or expression differs")
        near(restore["value_cm"], base["value"], "restore parameter")
        compare(restore["expected_body"], expected["bodies"][0], "restore body")
        require(edit["value_cm"] != restore["value_cm"], "probe makes no edit")
        literal = normalize_expression(edit["expression"])
        require(literal.endswith(" mm"), "probe has nonliteral edit expression")
        near(float(literal[:-3]) / 10, edit["value_cm"], "edited literal")
        changed = deepcopy(expected)
        parameter = indexed(changed["parameters"], "role")[probe["role"]]
        parameter.update(expression=edit["expression"], value=edit["value_cm"])
        body = cylinder(native, changed, case["mode"])
        compare(edit["expected_body"], body, "independent edited cylinder")
        changed["bodies"] = [body]
        edited.append(changed)
    return edited


def raw_body(state, expected, identities, label):
    compare(state, expected, label)
    require(state["parametric"] is True, f"{label}: parametric timeline missing")
    require(all(node["suppressed"] is False and node["type"] for node in state["timeline"]),
            f"{label}: timeline entity type or suppression missing")
    sketches = state["sketches"]
    require(len(sketches) == len(expected["profiles"]) and all(
        type(sketch["curves"]) is int and sketch["curves"] > 0
        and type(sketch["constraints"]) is int and type(sketch["dimensions"]) is int
        and type(sketch["fully_constrained"]) is bool for sketch in sketches),
        f"{label}: sketch observation is incomplete")
    (body,) = state["bodies"]
    for key in ("material", "appearance"):
        require(type(body[key]) is dict and all(isinstance(body[key][field], str) and body[key][field]
                                               for field in ("id", "name")),
                f"{label}: missing {key} identity")
        require(body[key]["id"] == identities[key], f"{label}: {key} ID differs from source graph")
    near(body["density_kg_per_cm3"], identities["density"], f"{label}: density", 1e-12)
    near(body["mass_kg"], expected["bodies"][0]["volume_cm3"] * identities["density"],
         f"{label}: mass", 1e-12)
    return {"body": {key: body[key] for key in ("material", "appearance")},
            "sketches": sketches,
            "timeline_types": [node["type"] for node in state["timeline"]]}
