# SPDX-License-Identifier: MIT

import json
from hashlib import sha256
from pathlib import Path


SOURCE = Path(__file__).with_suffix(".json")
SEEDS = {
    "block": dict(kind="block", width_mm=40, depth_mm=20, height_mm=10),
    "cylinder": dict(kind="cylinder", diameter_mm=20, height_mm=10),
    "sheet": dict(kind="sheet", thickness_mm=1),
}


def descriptor(row):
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
        written_recipe_sha256=sha256(json.dumps(
            row, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")).hexdigest(),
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
    operation.update(kind="feature_insert", arguments=arguments,
                     controls={name: control["property"] for name, control in row["controls"].items()})
    return dict(schema=1, recipe_sha256=builder["written_recipe_sha256"],
                seed=SEEDS[row["seed"]], profile=row.get("profile"), operation=operation,
                bindings={name: dict(owner=owner, field=field)
                          for name, (owner, field) in builder["native_fields"].items()})
