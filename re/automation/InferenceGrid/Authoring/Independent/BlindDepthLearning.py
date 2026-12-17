# SPDX-License-Identifier: MIT
"""Challenge owner-local blind depth bindings on separate native controls."""
import math

from CaseEvidence import CaseEvidence
from ExtrusionDimensions import Dimensions
from PlanChallenges import Require


def Observe(row, build):
    from convert import open_document
    Require(row[2]["case"]["recipe"] == "P03", "P03 control required")
    case = CaseEvidence(row)
    return dict(tokens=case["tokens"], source=case["source"], observations=ObserveSamples(case["samples"], build))


def ObserveSamples(samples, build):
    from convert import open_document
    observations = []
    for sample in samples:
        Require(sample["build"] == build, "different control build")
        features = [f for f in sample["native"]["feature_tree"]
                    if f["type"] == "Extrusion" and f.get("operation")]
        Require(len(features) == 1, "ambiguous native extrusion")
        feature = features[0]
        operation = feature["operation"]
        if (operation.get("end_condition") != 0 or operation.get("both_directions") is not False
                or operation.get("reverse_direction") is not False):
            continue
        Require(not any(feature[k] for k in ("suppressed", "error_code", "warning")), "invalid native extrusion")
        doc = open_document(sample["raw"], source_format="solidworks.sldprt", strict=True,
                            include_brep=False, include_tessellation=False)
        owners = [s for s in doc.feature_timeline if s.name == feature["name"]
                  and s.attributes.get("native_type") == "Extrusion"]
        Require(len(owners) == 1, "ambiguous decoded owner")
        owner = owners[0]
        signature = [owner.attributes.get(k) for k in
                     ("family_code", "schema_code", "operation_code", "termination_code")]
        Require(all(value is not None for value in signature), "incomplete extrusion identity")
        dimensions = Dimensions(sample["raw"], owner)
        Require(len(dimensions) == 1, "owner has multiple or missing scalars")
        name, scalar = next(iter(dimensions.items()))
        depth = operation.get("depth_m")
        Require(type(depth) in (int, float) and math.isfinite(depth) and depth > 0
                and math.isclose(scalar["value"], depth, rel_tol=1e-11, abs_tol=1e-13),
                "native depth mismatch")
        observations.append(dict(source=sample["source"], checkpoint=sample["checkpoint"],
                                 shape=signature + [[name]], depth_m=depth,
                                 scalar=scalar))
    Require(len({o["depth_m"] for o in observations}) >= 2, "control lacks edited depth")
    return observations


def Learn(training_rows, validation_rows, build, exposed):
    Require(len(training_rows) >= 2 and len(validation_rows) >= 2, "two cases per cohort required")
    cohorts = [[Observe(row, build) for row in rows] for rows in (training_rows, validation_rows)]
    return LearnEvidence(cohorts[0], cohorts[1], build, exposed)


def LearnEvidence(training, validation, build, exposed):
    Require(len(training) >= 2 and len(validation) >= 2, "two cases per cohort required")
    seen = set()
    cohorts = [training, validation]
    for cohort, is_training in zip(cohorts, (True, False), strict=True):
        for evidence in cohort:
            tokens = set(evidence["tokens"])
            Require(seen.isdisjoint(tokens), "control evidence overlaps")
            Require(tokens.issubset(exposed) if is_training else tokens.isdisjoint(exposed),
                    "training exposure or validation isolation failed")
            seen.update(tokens)
    training, validation = cohorts
    shapes = []
    for case in training:
        for observation in case["observations"]:
            if observation["shape"] not in shapes:
                shapes.append(observation["shape"])
    models = []
    for shape in shapes:
        selected = [[o for o in case["observations"] if o["shape"] == shape]
                    for cohort in cohorts for case in cohort]
        if any(len({o["depth_m"] for o in rows}) < 2 for rows in selected):
            continue
        if len({o["depth_m"] for rows in selected for o in rows}) < 3:
            continue
        models.append(dict(status="qualified_candidate", build=build, shape=shape, field="depth_m",
                           scalar_name=shape[-1][0], publication=False,
                           native_acceptance="not_established"))
    Require(models, "no owner shape independently challenged across both cohorts")
    return dict(status="qualified_candidates", models=models, training=training, validation=validation,
                publication=False, native_acceptance="not_established")



def Project(model, attributes, dimensions):
    Require(model.get("status") == "qualified_candidate" and model.get("publication") is False,
            "qualified candidate required")
    shape = [attributes.get(k) for k in ("family_code", "schema_code", "operation_code", "termination_code")]
    shape.append(sorted(dimensions))
    Require(shape == model["shape"], "owner shape or scalar name differs")
    name = model["scalar_name"]
    value = dimensions[name]["value"]
    Require(type(value) in (int, float) and math.isfinite(value) and value > 0, "invalid owner depth")
    return dict(status="candidate", field="depth_m", scalar_name=name, value=value,
                native_acceptance="not_established", publication=False)
