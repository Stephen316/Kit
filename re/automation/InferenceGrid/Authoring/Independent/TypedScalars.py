# SPDX-License-Identifier: MIT
import math
import json
from dataclasses import fields, is_dataclass
from enum import Enum

from interchange.Features.FeatureContract import FeatureDef
from interchange.Features.FeatureKinds import NativeFeature, ScaleFeature


# dimension units are normalized to the research pipeline's millimetres and degrees
# while unknown units retain their explicit spelling
# the caller can distinguish dimensionless ratios from unspecified quantities
def NormalizeScalar(quantity):
    value = quantity.value
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    unit = quantity.unit
    if unit == 'm':
        return 'mm', value * 1000
    if unit == 'rad':
        return 'deg', value * 180 / math.pi
    return unit, value


# typed scalar identities use native owner ids and parameter names rather than mutable feature names
def Operation(definition):
    result = {}
    if not is_dataclass(definition):
        return None
    for field in fields(definition):
        value = getattr(definition, field.name)
        if isinstance(value, Enum):
            result[field.name] = [type(value).__name__, value.name]
        elif type(value) is int and field.name.lower().endswith(("mode", "kind", "type", "condition")):
            result[field.name] = ["choice", value]
        elif value is None or isinstance(value, bool):
            result[field.name] = value
        elif isinstance(value, str):
            result[field.name] = ["text", bool(value)]
        elif all(hasattr(value, axis) for axis in "xyz"):
            result[field.name] = [type(value).__name__, [getattr(value, axis) != 0 for axis in "xyz"]]
        else:
            result[field.name] = type(value).__name__
    return json.dumps(result, sort_keys=True, separators=(",", ":"))


def TypedScalars(document):
    steps = {}
    for step in document.feature_timeline:
        if step.id in steps:
            raise ValueError('duplicate feature identity: ' + step.id)
        if isinstance(step.definition, FeatureDef) and not isinstance(step.definition, NativeFeature):
            steps[step.id] = step
    result = []
    seen = set()
    driving_owners = {p.owner_id for p in document.parameters if p.role.value == 'driving'}
    for p in document.parameters:
        step = steps.get(p.owner_id)
        if step is None or p.role.value != 'driving':
            continue
        normalized = NormalizeScalar(p.value)
        if normalized is None:
            continue
        key = (step.id, p.name)
        if key in seen:
            raise ValueError('ambiguous owner scalar: ' + repr(key))
        seen.add(key)
        unit, value = normalized
        result.append(dict(owner=step.id, definition=type(step.definition).__name__,
                           parameter=p.name, unit=unit, value=value))
    for step in steps.values():
        if step.id in driving_owners or not isinstance(step.definition, ScaleFeature):
            continue
        vector = step.definition.factors
        parts = (vector.x, vector.y, vector.z)
        if not all(type(v) in (int, float) and math.isfinite(v) for v in parts) or len(set(parts)) != 1:
            continue
        key = (step.id, 'definition.factors')
        if key in seen:
            raise ValueError('ambiguous owner scalar: ' + repr(key))
        seen.add(key)
        result.append(dict(owner=step.id, definition=type(step.definition).__name__,
                           parameter='definition.factors', unit='ratio', value=parts[0]))
    for row in result:
        row["operation"] = Operation(steps[row["owner"]].definition)
        row["native_type"] = steps[row["owner"]].attributes.get("native_type")
    return [row for row in result if row["operation"] and isinstance(row["native_type"], str) and row["native_type"]]
