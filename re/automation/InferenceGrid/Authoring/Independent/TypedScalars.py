# SPDX-License-Identifier: MIT
import math
import json
from dataclasses import fields, is_dataclass
from enum import Enum

from interchange.Features.FeatureContract import FeatureDef
from interchange.Features.FeatureKinds import NativeFeature, ScaleFeature


# dimension units are normalized to the research pipeline's millimetres and degrees
# and unsupported units are held before serialization
# empty unit remains distinct from ratio and count
def NormalizeScalar(quantity):
    value = quantity.value
    if type(value) not in (int, float) or not math.isfinite(value):
        return None
    unit = quantity.unit
    if unit == 'm':
        unit, value = 'mm', value * 1000
    elif unit == 'rad':
        unit, value = 'deg', value * (180 / math.pi)
    if unit not in ('', 'mm', 'deg', 'ratio', 'count') or not math.isfinite(value):
        return None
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
            reference = field.name.endswith(("Id", "_id", "_reference"))
            result[field.name] = ["reference", bool(value)] if reference else ["text", value]
        elif all(hasattr(value, axis) for axis in "xyz"):
            components = [getattr(value, axis) for axis in "xyz"]
            if not all(type(v) in (int, float) and math.isfinite(v) for v in components):
                return None
            result[field.name] = [type(value).__name__, [(v > 0) - (v < 0) for v in components]]
        else:
            result[field.name] = type(value).__name__
    return json.dumps({"version": 2, "fields": result}, sort_keys=True, separators=(",", ":"), allow_nan=False)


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
