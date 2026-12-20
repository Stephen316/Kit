# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import dist, isclose, isfinite, pi


CONTROLS = {
    "perimeter-circle-radius": "radius_mm",
    "centerpoint-straight-slot-width": "width_mm",
    "parallelogram-width": "width_mm",
}


def Number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("sketch control requires a finite number")
    return float(value)


def Near(actual, expected):
    return isclose(Number(actual), Number(expected), rel_tol=1e-9, abs_tol=1e-6)


def Require(condition, message):
    if not condition:
        raise ValueError(message)


def Point(value):
    Require(isinstance(value, (list, tuple)) and len(value) == 3, "invalid sketch point")
    return tuple(Number(item) for item in value)


def SamePoint(actual, expected):
    return all(Near(a, b) for a, b in zip(Point(actual), expected))


def Segment(entity, first, second):
    start, end = Point(entity.get("start_mm")), Point(entity.get("end_mm"))
    return ((SamePoint(start, first) and SamePoint(end, second)) or
            (SamePoint(start, second) and SamePoint(end, first)))


def MatchLines(lines, pairs):
    remaining = list(lines)
    for first, second in pairs:
        matches = [e for e in remaining if Segment(e, first, second)]
        Require(len(matches) == 1, "sketch line geometry differs or repeats")
        line = matches[0]
        Require(Near(line.get("length_mm"), dist(first, second)), "sketch line length differs")
        remaining.remove(line)
    Require(not remaining, "unexpected sketch line")


def Circle(sketch, size):
    entities = sketch["entities"]
    Require(len(entities) == 1 and entities[0].get("kind") == "circle" and
            entities[0].get("construction") is False, "expected one nonconstruction circle")
    circle = entities[0]
    Require(SamePoint(circle.get("center_mm"), (0, 0, 0)) and
            Near(circle.get("radius_mm"), size) and Near(circle.get("length_mm"), 2*pi*size),
            "circle geometry differs from radius")
    Require(sketch.get("region_count") == 1 and Near(sketch.get("section_area_mm2"), pi*size*size),
            "circle area differs from radius")


def Slot(sketch, size):
    entities = sketch["entities"]
    Require(len(entities) == 5, "slot entity count differs")
    arcs = [e for e in entities if e.get("kind") == "arc" and e.get("construction") is False]
    lines = [e for e in entities if e.get("kind") == "line" and e.get("construction") is False]
    spines = [e for e in entities if e.get("kind") == "line" and e.get("construction") is True]
    Require(len(arcs) == 2 and len(lines) == 2 and len(spines) == 1, "slot entity roster differs")
    radius = size / 2
    for x in (-15, 15):
        matches = [e for e in arcs if SamePoint(e.get("center_mm"), (x, 0, 0))]
        Require(len(matches) == 1, "slot cap center differs or repeats")
        cap = matches[0]
        Require(Near(cap.get("radius_mm"), radius) and Near(cap.get("length_mm"), pi*radius)
                and Segment(cap, (x, -radius, 0), (x, radius, 0)), "slot cap differs from width")
    MatchLines(lines, [((-15,-radius,0),(15,-radius,0)),((-15,radius,0),(15,radius,0))])
    MatchLines(spines, [((-15,0,0),(15,0,0))])
    Require(sketch.get("region_count") == 1 and Near(sketch.get("section_area_mm2"), 30*size+pi*radius*radius),
            "slot area differs from width")


def Parallelogram(sketch, size):
    entities = sketch["entities"]
    Require(len(entities) == 4 and all(e.get("kind") == "line" and e.get("construction") is False for e in entities),
            "parallelogram entity roster differs")
    a, b, c, d = (0,0,0), (size,0,0), (size+10,20,0), (10,20,0)
    MatchLines(entities, [(a,b),(b,c),(c,d),(d,a)])
    Require(sketch.get("region_count") == 1 and Near(sketch.get("section_area_mm2"), 20*size),
            "parallelogram area differs from width")


def CheckControls(recipe, reading, values):
    if recipe not in CONTROLS:
        return
    name = CONTROLS[recipe]
    try:
        Require(isinstance(reading, dict) and isinstance(values, dict), "invalid sketch control inputs")
        size = Number(values[name])
        Require(size > 0, "sketch control must be positive")
        binding = reading["parameter_bindings"][name]
        Require(isinstance(binding, dict) and binding.get("owner") == "RecipeProfile" and
                binding.get("field") == "profile." + name and binding.get("name") == name and
                binding.get("driven_state") == 2 and Near(binding.get("value"), size),
                "driving dimension readback differs")
        sketches = reading["sketches"]
        Require(isinstance(sketches, list) and len(sketches) == 1 and
                isinstance(sketches[0], dict) and sketches[0].get("name") == "RecipeProfile", "sketch owner differs")
        sketch = sketches[0]
        Require(isinstance(sketch.get("entities"), list) and all(isinstance(e, dict) for e in sketch["entities"]),
                "invalid sketch entities")
        {"perimeter-circle-radius": Circle, "centerpoint-straight-slot-width": Slot,
         "parallelogram-width": Parallelogram}[recipe](sketch, size)
    except (KeyError, TypeError, IndexError, OverflowError) as error:
        raise ValueError("invalid or incomplete sketch control reading") from error
