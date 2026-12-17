# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

# fixed native operations must validate their seeds without introducing fictitious controls
KFixedOperations = {
    "fillet-face": "fixed_fillet",
    "fillet-full-round": "fixed_fillet",
    "fillet-asymmetric": "fixed_fillet",
    "combine-add": "combine",
    "combine-common": "combine",
    "combine-subtract": "combine",
    "copy-body": "body_operation",
    "delete-body": "body_operation",
    "chamfer-distance-distance": "fixed_chamfer",
    "chamfer-vertex": "fixed_chamfer",
    "chamfer-offset-face": "fixed_chamfer",
    "chamfer-face-face": "fixed_chamfer",
}

# fixed seeds and distinct overrides exercise the registered operation contracts
KCompileCases: tuple[tuple[str, dict[str, float]], ...] = (
    *((RecipeKey, {}) for RecipeKey in KFixedOperations),
    ("mirror-body", {"seed_width_mm": 32}),
    ("mirror-body", {"seed_width_mm": 40}),
    ("mirror-body", {"seed_width_mm": 43.5}),
    ("mirror-body", {"seed_width_mm": 48}),
    ("draft-neutral", {"angle_deg": 1}),
    ("draft-neutral", {"angle_deg": 5}),
    ("draft-neutral", {"angle_deg": 7.25}),
    ("draft-neutral", {"angle_deg": 10}),
    ("scale-body", {"factor": 1.25}),
    ("scale-body", {"factor": 2}),
    ("scale-body", {"factor": 2.375}),
    ("scale-body", {"factor": 3}),
    ("move-body", {"dx_mm": 5}),
    ("move-body", {"dx_mm": 10}),
    ("move-body", {"dx_mm": 12.5}),
    ("move-body", {"dx_mm": 20}),
    ("shell", {"thickness_mm": 0.5}),
    ("shell", {"thickness_mm": 1.75}),
    ("shell", {"thickness_mm": 3}),
    ("hole-simple", {"diameter_mm": 4}),
    ("hole-simple", {"diameter_mm": 7.25}),
    ("hole-simple", {"diameter_mm": 8}),
    ("chamfer-angle-distance", {"distance_mm": 0.5}),
    ("chamfer-angle-distance", {"distance_mm": 2.75}),
    ("chamfer-angle-distance", {"distance_mm": 5}),
    ("fillet-constant", {"radius_mm": 0.5}),
    ("fillet-constant", {"radius_mm": 2.5}),
    ("fillet-constant", {"radius_mm": 5}),
    ("extrude-two-direction", {"depth1_mm": 13, "depth2_mm": 7}),
    ("extrude-midplane", {"depth_mm": 16}),
    ("extrude-offset-start", {"offset_mm": -7, "depth_mm": 12}),
    ("extrude-thin", {"length_mm": 37, "thickness_mm": 3}),
    ("extrude-up-to", {"plane_z_mm": 40, "diameter_mm": 8}),
    ("extrude-up-to", {"plane_z_mm": 30, "diameter_mm": 19.124}),
    ("extrude-up-to", {"plane_z_mm": 30, "diameter_mm": 19.261}),
    ("extrude-up-to", {"plane_z_mm": 30, "diameter_mm": 19.672}),
    ("revolve-two-direction", {"angle1_deg": 135, "angle2_deg": 60}),
    ("revolve-midplane", {"angle_deg": 120}),
    ("revolve-thin", {"radius_mm": 13, "thickness_mm": 3}),
    ("revolve-cut", {"inner_radius_mm": 7, "height_mm": 3}),
    ("revolve-cut", {"height_mm": 2.7535}),
    ("revolve-cut", {"height_mm": 2.0959}),
    ("revolve-cut", {"height_mm": 2.4795}),
    ("revolve-cut", {"height_mm": 2.9727}),
    ("revolve-cut", {"height_mm": 0.0001}),
    ("revolve-cut", {"height_mm": 9.9999}),
)

# malformed inputs must fail at compilation rather than becoming native application requests
KInvalidCases: tuple[dict[str, object], ...] = (
    {"recipe": "invented"},
    {"recipe": "extrude-surface"},
    {"recipe": "extrude-midplane", "parameters": {"unexpected": 1}},
    {"recipe": "extrude-midplane", "parameters": {"depth_mm": True}},
    {"recipe": "extrude-midplane", "parameters": {"depth_mm": float("nan")}},
    {"recipe": "extrude-midplane", "parameters": {"depth_mm": float("inf")}},
    {"recipe": "extrude-midplane", "parameters": {"depth_mm": 0}},
    {"recipe": "extrude-midplane", "parameters": {"depth_mm": "10"}},
    {"recipe": "extrude-up-to", "parameters": {"plane_z_mm": 10}},
    {"recipe": "extrude-up-to", "parameters": {"diameter_mm": 20}},
    {
        "recipe": "revolve-two-direction",
        "parameters": {"angle1_deg": 300, "angle2_deg": 90},
    },
    {"recipe": "revolve-midplane", "parameters": {"inner_radius_mm": 21}},
    {"recipe": "revolve-cut", "parameters": {"height_mm": 10}},
    {"recipe": "revolve-cut", "parameters": {"outer_radius_mm": 11}},
    {"recipe": "revolve-thin", "options": {"basis": "XY"}},
    {"recipe": "extrude-midplane", "options": {"direction": True}},
    {"recipe": "extrude-midplane", "options": {"direction": -1}},
    {"recipe": "extrude-midplane", "options": {"unregistered": 1}},
    {"recipe": "extrude-thin", "options": {"variant": "closed-contour-thin-feature"}},
    {"recipe": "extrude-up-to", "options": {"variant": "up-to-next"}},
    {"recipe": "extrude-up-to", "options": {"variant": "up-to-vertex"}},
    {"recipe": "extrude-midplane", "options": {"program": {"schema": 1}}},
)
