from collections import Counter
from math import isclose, isfinite


def native_source_evidence(document, bound):
    if (
        document is not None
        and document.get("source", {}).get("sha256") != bound["source_sha256"]
    ):
        raise ValueError("reader source differs from bound native observations")
    observed = bound["observations"]
    tree = observed.get("feature_tree")
    sketches = observed.get("sketches")
    if (
        not isinstance(tree, list)
        or not isinstance(sketches, list)
        or any(
            not isinstance(row, dict) or not isinstance(row.get("name"), str)
            for row in [*tree, *sketches]
        )
    ):
        raise ValueError("native source lacks feature and sketch observation lists")
    comparisons = []
    for key, native_rows in (("feature_timeline", tree), ("sketches", sketches)):
        reader_rows = (
            document.get(key, {}).get("$tuple", []) if document is not None else []
        )
        native_names = Counter(
            row.get("name") for row in native_rows if isinstance(row, dict)
        )
        reader_names = Counter(
            row.get("name") for row in reader_rows if isinstance(row, dict)
        )
        for index, row in enumerate(reader_rows):
            if len(comparisons) >= 4096:
                raise ValueError("native source comparison exceeds 4096 witnesses")
            name = row.get("name")
            status = (
                "matched"
                if native_names[name] == reader_names[name] == 1
                else (
                    "missing_native_name"
                    if native_names[name] == 0
                    else "ambiguous_name"
                )
            )
            comparisons.append(
                {
                    "path": f"/{key}/$tuple/{index}/name",
                    "scope": "reader_name_presence_only",
                    "name": name,
                    "status": status,
                }
            )
            if key != "feature_timeline" or status != "matched":
                continue
            native = next(item for item in tree if item.get("name") == name)
            operation = native.get("operation") or {}
            definition = row.get("definition") or {}
            length = definition.get("length") or {}
            depth = operation.get("depth1_m")
            depth_contract = operation.get("kind") == "extrude" and operation.get("end1") in (0, 6)
            if (native.get("type") == "Extrusion" and operation.get("end_condition") == 0
                    and operation.get("both_directions") is False):
                depth = operation.get("depth_m")
                depth_contract = True
            value = length.get("value")
            if (
                depth_contract
                and definition.get("$type") == "ExtrusionFeature"
                and length.get("$type") == "ParameterValue"
                and length.get("unit") == "mm"
                and length.get("kind") == {"$enum": "ValueKind", "value": "length"}
                and type(depth) in (float, int)
                and type(value) in (float, int)
                and isfinite(depth)
                and isfinite(value)
            ):
                comparisons.append(
                    {
                        "path": f"/{key}/$tuple/{index}/definition/length/value",
                        "scope": "primary_extrusion_depth_only",
                        "status": (
                            "matched"
                            if isclose(
                                value, depth * 1000, rel_tol=1e-10, abs_tol=1e-10
                            )
                            else "mismatch"
                        ),
                        "reader_mm": value,
                        "native_mm": depth * 1000,
                        "relative_tolerance": 1e-10,
                        "absolute_tolerance_mm": 1e-10,
                    }
                )
    if len(comparisons) > 4096:
        raise ValueError("native source comparison exceeds 4096 witnesses")
    return {
        **{
            key: bound[key]
            for key in (
                "source_sha256",
                "capture_result_sha256",
                "report_sha256",
                "bundle_sha256",
                "verification_mode",
                "independent",
            )
        },
        "inventory_qualification": "bounded_observations_only",
        "reader_comparison": "unsupported" if document is None else "bounded",
        "comparisons": comparisons,
        "observed_feature_nodes": len(tree),
        "observed_sketches": len(sketches),
        "source_measurements": {
            key: observed[key]
            for key in (
                "body_count",
                "surface_body_count",
                "volume_mm3",
                "center_of_mass_mm",
                "bounds_mm",
                "open_status",
            )
            if key in observed
        },
        "mass_geometry_comparison": "unavailable_design_only_reader",
        "complete_inventory_comparison": "not_established",
    }
