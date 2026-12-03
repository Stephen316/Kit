"""Compare every recorded endpoint state with the neutral cylinder and pinned edit requests."""

import json
from math import pi


def residuals(source, artifacts):
    from interchange import CadDocument
    from interchange.geometry.Models.GeometryCurves import CircleGeometry

    model = CadDocument.from_json(source.decode())
    circle, = (
        entity.geometry for entity in model.sketches[0].entities
        if isinstance(entity.geometry, CircleGeometry)
    )
    center_x, center_y = circle.center.x / 10, circle.center.y / 10
    radius = circle.radius / 10
    density = model.materials[0].Density / 1e6
    roles = ("d1", "d3")
    expressions = {parameter.name: parameter.expression.source for parameter in model.parameters}
    probes = json.loads(artifacts["Intake.json"])["probes"]
    stages, states, maxima = 0, 0, {}
    for name, value in artifacts.items():
        if not name.endswith("-NativeStage.json"):
            continue
        stage = json.loads(value)
        stages += 1
        for phase, observed in stage["observations"].items():
            states += 1
            expected = {role: expressions[role] for role in roles}
            if phase == "edited" or "ReopenEdited" in stage["stage"]:
                role = "d1" if stage["stage"].startswith("Probe1") else "d3"
                expected[role] = probes[role]
            measured = {parameter["name"]: parameter["expression"] for parameter in observed["parameters"]}
            assert {role: measured[role] for role in roles} == expected
            along, against = (float(expected[role].removesuffix(" mm")) * 0.1 for role in roles)
            height = along + against
            volume = pi * radius ** 2 * height
            ideal = {
                "volume_cm3": volume,
                "area_cm2": 2 * pi * radius * (radius + height),
                "mass_kg": volume * density,
                "density_kg_per_cm3": density,
            }
            body, = observed["bodies"]
            errors = {
                f"relative_{key}": abs(body[key] - target) / target
                for key, target in ideal.items()
            }
            errors["relative_internal_mass"] = abs(body["mass_kg"] / (
                body["volume_cm3"] * body["density_kg_per_cm3"]
            ) - 1)
            errors["absolute_centroid_component_cm"] = max(
                abs(got - want) for got, want in zip(
                    body["center_cm"], (center_x, center_y, (along - against) / 2), strict=True
                )
            )
            for name, amount in errors.items():
                if name not in maxima or amount > maxima[name]["value"]:
                    maxima[name] = {"value": amount, "stage": stage["stage"], "phase": phase}
    return {"stages": stages, "states": states, "maxima": maxima}
