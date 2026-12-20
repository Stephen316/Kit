# SPDX-License-Identifier: MIT

import json
from hashlib import sha256
from math import isfinite
from pathlib import Path


SOURCE = Path(__file__).with_suffix(".json")
SEEDS = {
    "block": dict(kind="block", width_mm=40, depth_mm=20, height_mm=10),
    "cylinder": dict(kind="cylinder", diameter_mm=20, height_mm=10),
    "sheet": dict(kind="sheet", thickness_mm=1),
}
DATUM_PLANES = {"Front Plane", "Top Plane", "Right Plane"}


def points(values, minimum):
    return len(values) >= minimum and all(
        len(point) == 3 and all(type(value) in (float, int) and isfinite(value) for value in point)
        for point in values
    )


def check_setup(row):
    planes = set(DATUM_PLANES)
    sketches, surfaces = set(), set()
    names = planes | {"SeedFeature", "SeedProfile", "InsertSheetSeed", "InsertProfile"}
    for step in row.get("setup", []):
        kind, name = step["kind"], step["name"]
        if not name or name in names:
            raise ValueError(f"{row['id']}: duplicate or empty setup name {name!r}")
        if kind == "plane" and step["from"] in planes and isfinite(step["offset_mm"]) and step["offset_mm"] != 0:
            planes.add(name)
        elif kind == "polyline_sketch" and step["plane"] in planes and points(step["points_mm"], 2):
            sketches.add(name)
        elif kind == "rectangle_sketch" and step["plane"] in planes and points([step["start_mm"], step["end_mm"]], 2):
            sketches.add(name)
        elif kind in ("planar_surface", "loft_surface"):
            profiles = step["profiles"]
            if len(profiles) != (1 if kind == "planar_surface" else 2) or not set(profiles) <= sketches:
                raise ValueError(f"{row['id']}: invalid surface profiles for {name}")
            surfaces.add(name)
        elif kind != "shell" or row["seed"] != "block" or not points([step["normal"]], 1) or step["thickness_mm"] <= 0:
            raise ValueError(f"{row['id']}: invalid setup step {name}")
        names.add(name)
    counts = (row.get("solid_bodies", 1), row["surface_bodies"])
    if any(type(count) is not int or count < 0 for count in counts) or not any(counts):
        raise ValueError(f"{row['id']}: invalid body counts")
    for selection in row["selections"]:
        kind = selection["kind"]
        if kind == "feature" and selection["name"] not in names:
            raise ValueError(f"{row['id']}: unknown selected feature {selection['name']}")
        if kind == "body" and "feature" in selection and selection["feature"] not in surfaces:
            raise ValueError(f"{row['id']}: unknown surface owner {selection['feature']}")


def descriptor(row):
    check_setup(row)
    source_hash = sha256(json.dumps(
        row, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
    ).encode("utf-8")).hexdigest()
    if (row["owner"], row["member"]) == ("IFeatureManager", "FeatureCutThicken"):
        surfaces = {step["name"] for step in row.get("setup", [])
                    if step["kind"] in ("planar_surface", "loft_surface")}
        consumed = set()
        for selection in row["selections"]:
            if selection["kind"] == "feature" and selection["name"] in surfaces:
                consumed.add(selection["name"])
            elif selection["kind"] == "body" and selection.get("body_type", "solid") == "surface":
                name = selection.get("feature")
                if name is None and len(surfaces) == 1:
                    name = next(iter(surfaces))
                if name not in surfaces:
                    raise ValueError("thicken-cut requires an unambiguous setup surface body")
                consumed.add(name)
        if not consumed:
            raise ValueError("thicken-cut requires a selected setup surface")
        row = dict(row, surface_bodies=len(surfaces - consumed))
    controls = row["controls"]
    return dict(
        applications=("solidworks",), modes=("qualification",), operation="feature_insert",
        defaults={name: control["default"] for name, control in controls.items()},
        domains={name: control["range"] for name, control in controls.items()},
        units=dict.fromkeys(controls, "mm"),
        native_fields={name: ("RecipeFeature", "definition." + control["property"])
                       for name, control in controls.items()},
        basis=("XY",), direction=(1,), supported_variants=(), unsupported_variants=(),
        written_edit=None, insert=row,
        written_recipe_sha256=source_hash,
    )


def load_builders():
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    rows = source["recipes"]
    builders = {row["id"]: descriptor(row) for row in rows}
    if source["schema_version"] != 1 or len(builders) != len(rows):
        raise ValueError("invalid or duplicate feature insert recipes")
    return builders


INSERT_BUILDERS = load_builders()


def insert_program(case, builder):
    row = builder["insert"]
    parameters = case["parameters"]
    arguments = {name: parameters[value[1:]] / 1000 if isinstance(value, str) and value.startswith("$") else value
                 for name, value in row["arguments"].items()}
    operation = {name: row[name] for name in (
        "owner", "member", "type", "definition", "selections", "readback", "surface_bodies",
    )}
    operation.update({name: row[name] for name in ("solid_bodies", "setup") if name in row})
    operation.update(kind="feature_insert", arguments=arguments,
                     controls={name: control["property"] for name, control in row["controls"].items()})
    return dict(schema=1, recipe_sha256=builder["written_recipe_sha256"],
                seed=None if row["seed"] is None else SEEDS[row["seed"]],
                profile=row.get("profile"), operation=operation,
                bindings={name: dict(owner=owner, field=field)
                          for name, (owner, field) in builder["native_fields"].items()})
