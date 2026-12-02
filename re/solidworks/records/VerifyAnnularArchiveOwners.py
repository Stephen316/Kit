# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt

import argparse
from hashlib import sha256
import json
from math import dist, isclose
from pathlib import Path
import subprocess
import sys

REVISION = "9e622542ab662366a47eb45f7b4761c2e5682694"
FIXTURE = Path("re/solidworks/v2026/corpus/curves-discovery/D19Annulus.SLDPRT")
FIXTURE_HASH = "2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439"
CORRELATION = "re/solidworks/records/CurveDiscoveryFieldCorrelation2026.json"
CORRELATION_HASH = "488ae90f7ff88edcb38b673d83601a2e7411523b85f1506acd38984a6961a83c"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def slot(node):
    return {"object": node.IndexValue, "span": [node.StartOffset, node.EndOffset]}


def source_owners(source):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.CirclePointIndex import FindCirclePoint
    from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeSpan import NativeNodeSpan
    from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

    link = ReadNativeLink(SldprtArchive.from_bytes(source), 0)
    for graph in (link.ConfigValue, link.ResolvedValue):
        state = graph.ReportValue
        check(state["completed"] and not state["missing_schemas"] and not state["provisional_schemas"],
              "typed linked archive does not complete")
    roots = tuple(node for node in link.ResolvedValue.RootsValue if node is not None)
    by_id = {NativeNodeId(node): node for node in roots
             if type(node.FieldsValue.get("f08")) is int and node.FieldsValue["f08"] >= 0}
    profile, = (node for node in roots if node.ClassValue.NameValue == "moProfileFeature_c")
    boss, = (node for node in roots if node.ClassValue.NameValue == "moExtrusion_c")
    history, = (node for node in roots if node.ClassValue.NameValue == "moHistoryFolder_c")
    history_rows = NativeRows(history.FieldsValue["f3c8"]["items"])
    extrude = ReadExtrude(link, boss, by_id)
    check(extrude.ProfileValue is profile and extrude.ParentsValue == (profile,)
          and str(extrude.ModeValue) == "blind" and not extrude.IsReversed,
          "typed terminal Boss does not own the linked blind profile")
    frame = ReadPrismFrame(profile, link.ConfigValue.RootValue, by_id)
    support = RequireNative(profile.FieldsValue["pd_f78"], "moCompRefPlane_c")
    frame_fields = ("origin", "x_axis", "y_axis", "z_axis")
    sketch = RequireNative(profile.FieldsValue["pd_f80"], "sgSketch")
    fields = sketch.FieldsValue
    points = [tuple(row["point"]["pos"][key] for key in ("x", "y"))
              for row in NativeRows(fields["points"])]
    arcs = []
    for row in NativeRows(fields["arcs"]):
        arc = row["arc"]
        seam, end, center = (FindCirclePoint(arc, key) for key in ("fc8", "fcc", "fdc"))
        check(row["flags"] == 0 and not arc["f54"] & 1 and arc["fd0"] == 1
              and arc["ext"] is None and seam == end and seam != center,
              "arc is not a local non-construction circle")
        arcs.append({"member": arc["f08"], "seam_slot": seam, "center_slot": center,
                     "center_m": points[center], "radius_m": dist(points[center], points[seam])})
    check(len(arcs) == 2 and len(points) == 3 and not fields["lines"]
          and arcs[0]["center_slot"] == arcs[1]["center_slot"], "expected two co-centered circles")
    dims = fields["dims"]
    display_list = RequireNative(dims["f118"], "suObList")
    displays = NativeRows(display_list.FieldsValue["items"])
    drivers = []
    for index, (row, shown) in enumerate(zip(NativeRows(dims["val_g1"]), displays, strict=True)):
        dimension = RequireNative(row["d"], "sgCircleDim")
        values = dimension.FieldsValue
        arc_slot = RequireNative(values["h1"], "sgArcHandle").FieldsValue["idx"]
        parameter = RequireNative(values["f28"], "moLengthParameter_c")
        value = parameter.FieldsValue["f58"]
        display = RequireNative(shown["o"], "moDisplayRadialDim_c")
        handle, = [RequireNative(item["o"], "moSkDimHandleRadial_c")
                   for item in NativeRows(display.FieldsValue["f850"])]
        check(arc_slot == index and values["f80"] == 3 and values["f68"] == parameter.FieldsValue["f68"] == 0
              and isclose(value, arcs[arc_slot]["radius_m"], rel_tol=0, abs_tol=1e-12)
              and handle.FieldsValue["ff0"] is sketch and handle.FieldsValue["ff8"] == index,
              "radius, arc and display do not select the same sketch object")
        drivers.append({"name": ReadNativeName(parameter), "value_m": value, "arc_slot": arc_slot,
                        "parameter": slot(parameter), "dimension": slot(dimension),
                        "display": slot(display), "display_handle": slot(handle)})
    check(len(drivers) == 2 and not dims["val_g2"] and not dims["val_g3"] and not dims["offset_dims"],
          "linked sketch has an unexpected driver roster")
    relation, = [row["d"] for row in NativeRows(dims["log_g1"])]
    fixed_slot = RequireNative(relation["h1"], "sgPointHandle").FieldsValue["idx"]
    check(relation["f80"] == 17 and fixed_slot == arcs[0]["center_slot"], "fixed center is not shared")
    chain_rows = NativeRows(profile.FieldsValue["d5c0"]["f2a8"])
    chains = []
    for row in chain_rows:
        chain = RequireNative(row["chain"], "moSketchChain_c")
        member, local = (tuple(item["v"] for item in NativeRows(chain.FieldsValue[key]["items"]))
                         for key in ("f08", "f60"))
        check(len(member) == len(local) == 1 and arcs[local[0]]["member"] == member[0],
              "chain does not select its own circular member")
        chains.append({**slot(chain), "member": member[0], "arc_slot": local[0]})
    check({row["arc_slot"] for row in chains} == {0, 1} and len(chains) == 2, "profile does not own both chains")
    return {"reader_revision": REVISION, "source_sha256": FIXTURE_HASH, "stream": link.StreamName,
            "history_items": [slot(RequireNative(row["o"], "moHistoryFeatItemData_c")) for row in history_rows],
            "profile": {"id": NativeNodeId(profile), "feature": slot(profile), "sketch": slot(sketch), "circles": arcs,
                        "native_point_ids": [row["point"]["f08"] for row in NativeRows(fields["points"])],
                        "support": {"native_id": support.FieldsValue["ff0"]["f00"], "reference": slot(support),
                                    "frame": {key: tuple(getattr(getattr(frame, key), axis) for axis in "xyz")
                                              for key in frame_fields}},
                        "radius_drivers": drivers, "fixed_center_slot": fixed_slot, "chains": chains},
            "extrusion": {"id": NativeNodeId(boss), "profile_id": NativeNodeId(extrude.ProfileValue),
                          "mode": str(extrude.ModeValue), "feature": slot(boss),
                          "depth_name": extrude.RequireDepth().DepthValue.name,
                          "depth_owner": dict(NativeNodeSpan(link, extrude.RequireDepth().Parameter)),
                          "depth_mm": extrude.RequireDepth().DepthValue.value_mm}}


def compare_observations(git, source):
    raw = subprocess.check_output([*git, "show", f"{REVISION}:{CORRELATION}"], timeout=15)
    check(sha256(raw).hexdigest() == CORRELATION_HASH, "native/typed correlation receipt differs")
    cases = {row["name"]: row for row in json.loads(raw)["case_ledger"]}
    counts = {"ControlCircle": (1, 1), "D01CircleRadius": (1, 1), "D19Annulus": (2, 1),
              "D20TwoCircles": (2, 2), "D21EightCircles": (8, 8)}
    witness = {}
    for name, count in counts.items():
        row = cases[name]
        centers = {segment["point_indices"]["center"] for segment in row["segments"]}
        check(count == (row["counts"]["full_circles"], len(centers))
              and row["admission"]["proven_schemas"] and row["admission"]["unresolved_reference_count"] == 0
              and all(observation["relation_verification_passed"] and observation["same_geometry_bindings_as_author"]
                      for observation in row["observations"].values()),
              f"{name}: linked comparison or independent native bindings differ")
        for item in row["radial_dimensions"]:
            handle = item["geometry_handles"]["h1"]
            check(handle["geometry_kind"] == "arc"
                  and isclose(item["parameter_value_m"], item["geometry_derived_value_m"], rel_tol=0, abs_tol=1e-12)
                  and [entry["role"] for entry in item["author_dimension_records"]]
                  == [f"curve-{handle['target_index']}"],
                  f"{name}: radial parameter does not match the observed arc owner")
        witness[name] = {"prepared_sha256": row["evidence"]["file_sha256"], "circles": count[0],
                         "unique_center_slots": count[1],
                         "center_slots": [segment["point_indices"]["center"] for segment in row["segments"]],
                         "radius_values_m": [item["parameter_value_m"] / (2 if item["dimension"]["fields"]["f80"] == 15 else 1)
                                             for item in row["radial_dimensions"]],
                         "phases": sorted(row["observations"])}
    d19 = cases["D19Annulus"]
    check(d19["evidence"]["file_sha256"] == FIXTURE_HASH, "D19 native proof selects different prepared bytes")
    for actual, measured in zip(source["profile"]["radius_drivers"], d19["radial_dimensions"], strict=True):
        bounds = measured["dimension"]["identity"]
        check(actual["name"] == measured["parameter_name"]["fields"]["f08"]
              and actual["dimension"]["span"] == [bounds["record_start"], bounds["record_end"]]
              and actual["arc_slot"] == measured["geometry_handles"]["h1"]["target_index"]
              and isclose(actual["value_m"], measured["parameter_value_m"], rel_tol=0, abs_tol=1e-12),
              "exact D19 read and native-correlated radial owner differ")
    return {"sha256": CORRELATION_HASH, "cases": witness}


def main():
    parser = argparse.ArgumentParser(description="Reproduce D19's populated linked source owners with PR #121")
    parser.add_argument("--reader", type=Path, required=True, help="trusted checkout of the exact PR #121 reader")
    parser.add_argument("--inputs-from", type=Path, default=Path(__file__).resolve().parents[3])
    arguments = parser.parse_args()
    root = arguments.reader.resolve(strict=True)
    git = ["git", "--no-replace-objects", "-C", str(root)]
    head = subprocess.check_output([*git, "rev-parse", "--verify", "HEAD"], timeout=15).decode().strip()
    check(head == REVISION, "archive-reader checkout differs from the frozen #121 revision")
    subprocess.run([*git, "diff", "--quiet", "HEAD", "--", "src"], timeout=15, check=True)
    check(not subprocess.check_output([*git, "ls-files", "--others", "--exclude-standard", "--", "src"], timeout=15),
          "archive-reader checkout has untracked source")
    source = (arguments.inputs_from / FIXTURE).read_bytes()
    check(sha256(source).hexdigest() == FIXTURE_HASH, "D19 differs from its fixed fixture digest")
    sys.path.insert(0, str(root / "src"))
    result = source_owners(source)
    result["native_binding_correlation"] = compare_observations(git, result)
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
