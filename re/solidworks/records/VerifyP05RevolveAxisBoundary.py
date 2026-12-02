import argparse
from hashlib import sha256
import importlib
import json
from math import dist
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
REVISIONS = {
    "121": "9e622542ab662366a47eb45f7b4761c2e5682694",
    "440": "0e40fbef3e1e845f5fcda95065ddb6821c453699",
}
P05 = Path("re/automation/PairedCaptures/P05/solidworks-c3d4361662e0")
P05_RECEIPT = "2961ec805b28ae02d8e84494079da804339d61aa6f925b286367fd24954634bd"
PRINCIPAL = Path("re/solidworks/v2026/PrincipalRevolveDiscoveryManifest01.json")
PRINCIPAL_RECEIPT = "dfbcd01d5def3dd1dbe32ee504c223c6fcd0a823d52fb413cf4e2f6fbe1afb53"
DIMENSIONS = ("sgPntPntHorDist", "sgPntPntVertDist")
FRESH = (
    ("partial_restore", Path("PartialAnnularReopenRetry/Capture/P05"),
     "c2d41f64cb8b25307494d04f5ee51fc9f3c5dfb5f9b4087684520baf5fd5827e",
     "bccef5109384751b7f106b4bec21ff2e7d8a7d2c44804fa6513306edea269205"),
    ("full_restore", Path("FullAngleOnlyNative/NativeAttempts/18ed2649f4f3cf7c-e129c33f/Capture/Cased1b7e3a81493e52a/P05"),
     "b81194f97ce15d259465fbd5460801754bca9a56891387009287bbc12995cace",
     "d70891948a9a96355de9a6f2c8de4e1c429c2627bb422d83fbe15a879f3b4ab5"),
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def pin(path, expected):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == expected, f"{path.name}: digest differs")
    return data


def run_git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args], timeout=15)


def vector(value):
    return value.x, value.y, value.z


def public_axis(document):
    feature = document.feature_timeline[-1]
    check("revol" in feature.name.casefold(), "Terminal public feature is not the selected revolution")
    definition = feature.definition
    axis_selection = getattr(definition, "AxisSelectionId", None)
    if axis_selection is not None:
        selected, = (row for row in document.selections if row.id == axis_selection)
        path = [row.entity_id for row in selected.path]
    else:
        path = None
    return {
        "kind": feature.kind.value,
        "definition": type(definition).__name__,
        "axis_entity_id": getattr(definition, "axis_entity_id", None),
        "axis_selection_path": path,
        "reversed": feature.attributes.get("native_reverse_direction", getattr(definition, "reversed", None)),
        "diagnostics": [row.code for row in document.diagnostics],
    }


def p05_cases(root):
    folder = root / P05
    receipt = json.loads(pin(folder / "receipt.json", P05_RECEIPT))
    measurements = json.loads(pin(folder / receipt["measurements"], receipt["measurement_receipt_sha256"]))
    check(not receipt["errors"] and not measurements["errors"], "Frozen P05 evidence failed")
    check(receipt["native_files"] == measurements["saves"], "P05 evidence saves disagree")
    for row in receipt["native_files"]:
        data = pin(folder / row["file"], row["sha256"])
        observed = measurements["observations"]["reopened_files"][row["file"]]
        check(observed["open_status"] == {"errors": 0, "warnings": 0}, "P05 native reopen was unhealthy")
        yield row["file"], row["sha256"], data, observed


def axis_owner(graph, *, inspect_refusal=False):
    from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
    from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
    from convert.adapters.solidworks.Core.TypedResolved.Lines.IsLineState import IsLineState
    from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
    from convert.adapters.solidworks.Core.TypedResolved.LineDimensions.ReadDimHandle import ReadDimHandle
    from convert.adapters.solidworks.Core.TypedResolved.ReadParents import ReadParents
    from convert.adapters.solidworks.Core.TypedResolved.Revolves.MapRevPoint import MapRevPoint
    from convert.adapters.solidworks.Core.TypedResolved.Revolves.ReadRevAxisRef import ReadRevAxisRef
    from convert.adapters.solidworks.Core.TypedResolved.Revolves.Profile.ReadAxisLine import ReadAxisLine
    from convert.adapters.solidworks.Core.TypedResolved.Revolves.Profile.ReadAxisPoint import ReadAxisPoint
    from convert.adapters.solidworks.Core.TypedResolved.Revolves.ReadRevOwners import ReadRevOwners

    features = IndexFeatures(graph)
    profile, = (row for row in features.values() if row.ClassValue.NameValue == "moProfileFeature_c")
    revolve, = (row for row in features.values() if row.ClassValue.NameValue == "moRevolution_c")
    selector = ReadRevAxisRef(revolve, profile, graph.ConfigValue.RootValue)
    check(any(parent is profile for parent in ReadParents(revolve)), "Revolve does not use this actual profile")
    sketch = profile.FieldsValue["pd_f80"]
    row = sketch.FieldsValue["lines"][selector.IndexValue]
    component = selector.SelectionValue.FieldsValue["f58"]
    result = {
        "profile_id": profile.FieldsValue["f08"],
        "revolve_id": revolve.FieldsValue["f08"],
        "selected_row": selector.IndexValue,
        "mark": selector.MarkValue,
        "component_object": component.IndexValue,
        "selection_archive_object": selector.SelectionValue.IndexValue,
        "wrapper_span": [selector.WrapperValue.StartOffset, selector.WrapperValue.EndOffset],
        "reverse_word": revolve.FieldsValue["f824"],
    }
    if not inspect_refusal:
        line = ReadAxisLine(row, selector)
        return {**result, "line_creation": line.CreationId, "local_point_rows": [line.StartValue, line.EndValue]}
    fields = row["line"]
    start = LineIndex(fields, "fc8_s", "fc8", 65535)
    end = LineIndex(fields, "fcc_s", "fcc", 65535)
    check(fields["f08"] == selector.MarkValue, "Line row and selector marks differ")
    points = sketch.FieldsValue["points"]
    positions = [points[index]["point"]["pos"] for index in (start, end)]
    local = [(point["x"] * 1000, point["y"] * 1000) for point in positions]
    frame = ReadPrismFrame(profile, graph.ConfigValue.RootValue, features, FrontOnly=False)
    world = [vector(MapRevPoint(frame, point)) for point in local]
    delta = tuple(b - a for a, b in zip(*world, strict=True))
    length = dist(*world)
    check(length > 0 and result["reverse_word"] in (0, 1), "Raw axis has no signed nonzero direction")
    raw = tuple(value / length for value in delta)
    effective = tuple(-value if result["reverse_word"] else value for value in raw)
    dimensions = sketch.FieldsValue["dims"]
    relations = []
    for index, record in enumerate(dimensions["log_g1"]):
        body = record["d"]
        handle = body["h1"]
        if handle.ClassValue.NameValue == "sgLineHandle" and ReadDimHandle(handle, "sgLineHandle") == selector.IndexValue:
            relations.append({"row": index, "code": body["f80"], "handle_object": handle.IndexValue})
    return {
        **result,
        "line_creation": fields["f0c"],
        "local_point_rows": [start, end], "local_points_mm": local, "world_points_mm": world,
        "raw_direction": raw, "effective_direction": effective,
        "line_fields": {"row_flags": row["flags"], **{key: fields.get(key) for key in
                        ("f20", "f54", "f56", "dflt", "has_name", "fd0", "fd4", "fe8")}},
        "line_gate": describe_stage(lambda: ReadAxisLine(row, selector).IndexValue),
        "point_gates": [describe_stage(lambda: ReadAxisPoint(points[index], index, selector.IndexValue).IndexValue)
                        for index in (start, end)],
        "axis_unary_relations": relations,
        "operation_guard_fields": {**{key: revolve.FieldsValue.get(key) for key in ("f820", "f824", "f828", "f870", "f8e8")},
                                   "f818_ordinary": IsLineState(revolve.FieldsValue.get("f818")),
                                   "profile_ng2": dimensions["ng2"]},
        "whole_owner_gate": describe_stage(lambda: len(ReadRevOwners(graph))),
        "resolved_map_end": graph.ResolvedValue.MapValue.CounterValue,
    }


def principal_controls(root):
    from convert import open_document
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
    from convert.adapters.solidworks.Core.TypedResolved.Revolves.ReadRevOwners import ReadRevOwners

    pins = json.loads(pin(root / PRINCIPAL, PRINCIPAL_RECEIPT))
    results = {}
    for row in pins["assets"]:
        source = pin(root / row["path"], row["sha256"])
        graph = ReadNativeLink(SldprtArchive.from_bytes(source), 0)
        observation = axis_owner(graph)
        (revolve,) = ReadRevOwners(graph)
        axis = revolve.FrameValue
        raw, effective = vector(axis.RawDirection), vector(axis.DirectionValue)
        check(dist(effective, tuple(-value if observation["reverse_word"] else value for value in raw)) < 1e-10,
              "Resolved native reversal did not govern the effective axis")
        document = open_document(source, source_format="solidworks.sldprt", include_brep=False)
        public = public_axis(document)
        expected_axis = f"sldprt:sketch:{observation['profile_id']}:line:{observation['mark']}"
        check(public["axis_selection_path"] and public["axis_selection_path"][-1] == expected_axis
              and public["reversed"] == bool(observation["reverse_word"]),
              "Qualified principal reader did not publish its typed axis and reversal")
        results[Path(row["path"]).stem] = {**observation, "public": public, "raw_axis": raw,
                                         "effective_axis": effective,
                                         "ordered_world_points": [vector(axis.StartValue), vector(axis.EndValue)]}
    check({row["reverse_word"] for row in results.values()} == {0, 1}, "Principal discovery lost the reversal contrast")
    return results


def source_disclosure(registry, archive, reader, *, trim=False):
    from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

    original = registry.MakeResolvedCtx
    extra = {name: (NativeField("Base", "sk.sgValG2Dim.FUN_4c59f080"),) for name in DIMENSIONS}
    if trim:
        extra["moSimpleSurfIdRep_c"] = (NativeField("Base", "er.FUN_4bbaa6a0"),)
        edge = (NativeField("Base", "er.FUN_4bba8790"), NativeField("Scalar", "f38", "i32"),
                NativeField("Scalar", "f3c", "i32"))
        extra.update(dict.fromkeys(("moSegmLeftTrimEdgeIdRep_c", "moSegmRightTrimEdgeIdRep_c"), edge))

    def scoped(*args, **kwargs):
        context = original(*args, **kwargs)
        context.LayoutsValue = {**context.LayoutsValue, **extra}
        context.SchemasValue = {**context.SchemasValue, **dict.fromkeys(extra, (1,))}
        return context

    with patch.object(registry, "MakeResolvedCtx", scoped):
        return reader(archive, 0)


def describe_stage(action):
    try:
        return {"result": action()}
    except (ValueError, KeyError, TypeError) as error:
        frames = error.__traceback__
        boundary = None
        while frames:
            local = frames.tb_frame.f_locals
            selected = local.get("NodeValue")
            owner = local.get("ReaderValue")
            if selected is not None and hasattr(owner, "Cursor"):
                boundary = [selected.ClassValue.NameValue, selected.IndexValue,
                            selected.StartOffset, owner.Cursor.GetOffset()]
            frames = frames.tb_next
        return {"refusal": str(error), "boundary": boundary}


def compare_axis_observation(owner, native):
    profile, = (item for item in native["sketches"] if item["name"] == "AnnulusProfile")
    segment, = (item for item in profile["entities"] if item["construction"] and item["type"] == 0)
    operation, = (item["operation"] for item in native["feature_tree"] if item["type"] == "Revolution")
    check(operation["axis_type"] == 10 and owner["reverse_word"] == int(operation["reverse_direction"]),
          "Native revolve selector kind or direction differs")
    check(owner["line_creation"] == segment["id"][1] and all(
        dist(actual, segment[key]) < 1e-8 for actual, key in
        zip(owner["world_points_mm"], ("start_world_mm", "end_world_mm"), strict=True)),
        "Native previewed construction segment and saved ordered axis endpoints differ")
    owned_relation = owner["axis_unary_relations"]
    expected_relation, = (row["type"] for row in profile["relations"] if len(row["entities"]) == 1
                          and row["entities"][0]["id"] == segment["id"])
    check(len(owned_relation) == 1 and owned_relation[0]["code"] == expected_relation == 17
          and owner["line_fields"]["f20"] == len(owned_relation),
          "Selected line's typed unary ownership contradicts the captured relation")
    selected = native.get("axis")
    if selected is not None:
        check(selected["id"] == segment["id"] and selected["selection_type"] == operation["axis_type"]
              and selected["construction"] and selected["is_boss"] and not selected["thin"],
              "Direct native Axis selection differs from the actual profile segment")
    return {
        "native_selection_type": operation["axis_type"], "construction_entity": segment["id"],
        "native_axis_object_measured": selected is not None, "reverse_direction": operation["reverse_direction"],
    }


def fresh_reopen_cases(root):
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    registry = importlib.import_module("convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut")
    results = {}
    for label, relative, receipt_sha, archive_sha in FRESH:
        folder = root / relative
        receipt = json.loads(pin(folder / "annular-reopen.json", receipt_sha))
        check(receipt["archive_sha256"] == archive_sha and receipt["executable_file_version"] == "34.4.1.1011"
              and receipt["open_status"] == {"errors": 0, "warnings": 0}, "Extra native reopen scope differs")
        restored, = folder.glob("*-final-restored.SLDPRT")
        archive = SldprtArchive.from_bytes(pin(restored, archive_sha))
        owner = axis_owner(source_disclosure(registry, archive, ReadNativeLink, trim=True), inspect_refusal=True)
        observations = [compare_axis_observation(owner, receipt[key]) for key in ("as_opened", "rebuilt")]
        check(observations[0] == observations[1] and observations[0]["native_axis_object_measured"],
              "Fresh selected native axis differs after rebuild")
        results[label] = {"archive_sha256": archive_sha, "receipt_sha256": receipt_sha,
                          "typed": owner, "native_axis_api": observations[0]}
    return results


def evaluate(root, reader_kind):
    from convert import open_document
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink

    registry = importlib.import_module("convert.adapters.solidworks.Archive.Resolved.ReadResolvedMut")
    result = {}
    for filename, digest, data, native in p05_cases(root):
        archive = SldprtArchive.from_bytes(data)
        feature, = (item for item in native["feature_tree"] if item["type"] == "Revolution")
        observed = feature["operation"]
        check(observed["axis_type"] == 10 and not observed["reverse_direction"],
              "P05 native selector or direction differs from the frozen cohort")
        public = public_axis(open_document(data, source_format="solidworks.sldprt", include_brep=False))
        check(public["definition"] == "NativeFeatureDefinition" and not public["axis_selection_path"]
              and not public["axis_entity_id"], "The frozen public fallback changed")
        observations = {"sha256": digest, "native_operation": observed, "public": public,
                        "linked": describe_stage(lambda: ReadNativeLink(archive, 0).ResolvedValue.MapValue.CounterValue)}
        if reader_kind == "121":
            check(observations["linked"] == {
                "refusal": "unsupported SOLIDWORKS body class sgPntPntHorDist schema 1",
                "boundary": ["sgPntPntHorDist", 201, 7812, 7833],
            }, "P05's baseline linked refusal changed")
            observations["source_g2_probe"] = describe_stage(
                lambda: axis_owner(source_disclosure(registry, archive, ReadNativeLink)))
            check(observations["source_g2_probe"] == {
                "refusal": "unsupported SOLIDWORKS body class moSimpleSurfIdRep_c schema 1",
                "boundary": ["moSimpleSurfIdRep_c", 252, 13824, 13849],
            }, "P05's G2-only trim refusal changed")
            observations["source_g2_trim_probe"] = describe_stage(
                lambda: axis_owner(source_disclosure(registry, archive, ReadNativeLink, trim=True), inspect_refusal=True))
            owner = observations["source_g2_trim_probe"].get("result")
            check(owner is not None, f"{filename}: previously witnessed held-out axis owner refused")
            check(owner["line_gate"]["refusal"] == "typed line ring has unqualified entity ownership or geometry"
                  and owner["whole_owner_gate"]["refusal"]
                  == "ordinary revolve direction type or converted sketch state is unqualified",
                  "P05's ordinary semantic admission boundary changed")
            observations["captured_sketch_axis"] = compare_axis_observation(owner, native)
        else:
            check(observations["linked"]["refusal"] == "ordinary resolved graph has an unsupported manager suffix",
                  "P05's published manager admission boundary changed")
        result[filename] = observations
    return result


def main():
    parser = argparse.ArgumentParser(description="Evaluate the frozen revolve axis selector against existing SDK readers.")
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--reader-kind", choices=REVISIONS, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--fresh-native-root", type=Path)
    args = parser.parse_args()
    revision = REVISIONS[args.reader_kind]
    check(run_git(args.reader, "rev-parse", "--verify", "HEAD").decode().strip() == revision,
          "Reader revision differs from the frozen comparison")
    check(not run_git(args.reader, "status", "--porcelain", "--untracked-files=all", "--", "src"),
          "Reader checkout has changed source files")
    sys.path.insert(0, str(args.reader / "src"))
    report = {"revision": revision, "p05": evaluate(args.fixtures, args.reader_kind)}
    if args.reader_kind == "121":
        report["principal_discovery"] = principal_controls(args.reader)
        if args.fresh_native_root is not None:
            report["fresh_p05_reopens"] = fresh_reopen_cases(args.fresh_native_root)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
