"""Offline annular history and public admission audit against immutable controls."""

import argparse
from hashlib import sha256
from io import BytesIO
from json import dumps, loads
from math import cos, isclose, radians, sin
from os import environ
from pathlib import Path
from subprocess import check_output, run
import sys
from tempfile import TemporaryDirectory

P05 = "re/automation/PairedCaptures/P05/solidworks-c3d4361662e0/"
CAPTURE = "466dcb172dfa3803463e07ccde963ba01671d200"
AUDIT_REVISION = "81669d72aaf919e3950f9ab47a0a5bda9162117f"
D19 = "re/solidworks/v2026/corpus/curves-discovery/D19Annulus.SLDPRT"
CONTROLS = {
    "historical_full_revolution": (CAPTURE, P05 + "P05-solidworks-baseline-a.SLDPRT",
        "c3d4361662e0465270539916f4a727fda26436a45aa034f2bfbaef2f02b7c9fb"),
    "historical_quarter_revolution": (CAPTURE, P05 + "P05-solidworks-edit-angle_deg-90.SLDPRT",
        "ced76f20a0a6319d6eb0e3d2be3019a567204b922d0f648c100fd7bb4662b61c"),
    "discovery_concentric_extrusion": (AUDIT_REVISION, D19,
        "2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439"),
}
PARTITION = "Contents/Config-0-Partition"
GHOST = "Contents/Config-0-GhostPartition"


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def blob(root, revision, path, pin):
    content = check_output(["git", "cat-file", "blob", f"{revision}:{path}"], cwd=root)
    verify(digest(content) == pin, f"source digest mismatch: {path}")
    return content


def mass(inner, outer, height, angle, center=(0, 0), direction=1):
    theta = radians(angle)
    radial = outer**2 - inner**2
    centroid_factor = 2 * (outer**3 - inner**3) / (3 * theta * radial)
    end_area = 0 if angle == 360 else 2 * (outer - inner) * height
    return {
        "volume_mm3": theta * radial * height / 2,
        "surface_area_mm2": theta * (radial + (inner + outer) * height) + end_area,
        "center_mm": [center[0] + centroid_factor * sin(theta),
                      center[1] + direction * centroid_factor * (1 - cos(theta)), height / 2],
    }


def equal_geometry(actual, expected):
    return (
        isclose(actual["volume_mm3"], expected["volume_mm3"], rel_tol=1e-9, abs_tol=1e-6)
        and all(isclose(a, e, rel_tol=1e-9, abs_tol=1e-6)
                for a, e in zip(actual["center_mm"], expected["center_mm"], strict=True))
    )


def compare_intents(obligations, prospective):
    source_dir = Path(__file__).parent
    original = loads((source_dir / "AuthoringCases.json").read_bytes())["cases"]
    for request, expectation in zip(original, obligations["expectations"], strict=True):
        params = dict(request["parameters"])
        baseline = mass(params["inner_radius_mm"], params["outer_radius_mm"],
                        params["height_mm"], params["angle_deg"])
        verify(equal_geometry(baseline, expectation["baseline"]), "existing frozen baseline differs")
        for name, edit in expectation["edits"].items():
            changed = {**params, name: edit["value"]}
            predicted = mass(changed["inner_radius_mm"], changed["outer_radius_mm"],
                             changed["height_mm"], changed["angle_deg"])
            verify(equal_geometry(predicted, edit), f"existing frozen edit differs: {name}")
    for row in prospective:
        inputs = row["inputs"]
        result = mass(inputs["inner_radius_mm"], inputs["outer_radius_mm"],
                      inputs["height_mm"], inputs.get("angle_deg", 360),
                      inputs.get("center_xy_mm", (0, 0)), inputs.get("direction", 1))
        verify(equal_geometry(result, row["expected"])
               and isclose(result["surface_area_mm2"], row["expected"]["surface_area_mm2"],
                           rel_tol=1e-9, abs_tol=1e-6),
               f"new frozen geometry differs: {row['id']}")


def compact(document):
    sketch, = document.sketches
    operation, = (node for node in document.feature_timeline
                  if node.sketch_id == sketch.id and node.name != sketch.name)
    definition = operation.definition
    entities = []
    for entity in sketch.entities:
        row = {"kind": entity.kind.value, "construction": entity.construction,
               "fixed": entity.fixed}
        if row["kind"] == "circle":
            row.update(center_mm=[entity.geometry.center.x, entity.geometry.center.y],
                       radius_mm=entity.geometry.radius)
        entities.append(row)
    body, = document.bodies
    return {
        "timeline_count": len(document.feature_timeline),
        "sketch_name": sketch.name,
        "sketch_id": sketch.id,
        "operation": {"name": operation.name, "id": operation.id,
                      "kind": type(definition).__name__,
                      "angle_deg": getattr(getattr(definition, "angle", None), "value", None),
                      "axis": getattr(definition, "axis_entity_id", None),
                      "depth_mm": getattr(getattr(definition, "length", None), "value", None)},
        "entities": entities,
        "constraints": sorted(item.kind for item in sketch.constraints),
        "drivers": [{"name": value.name, "owner": value.owner_id, "value": value.value.value,
                     "unit": value.value.unit} for value in document.parameters],
        "bodies": [len(document.bodies), body.topology.solid_count],
        "body_summary_volume_mm3": body.topology.volume,
        "global_brep": None if document.brep is None else {
            "bodies": len(document.brep.bodies), "faces": len(document.brep.faces),
            "edges": len(document.brep.edges), "vertices": len(document.brep.vertices)},
        "raw_payload_count": len(document.brep_payloads),
        "diagnostics": [d.code for d in document.diagnostics],
    }


def write_refusal(document, writer):
    sentinel = b"annular-write-sentinel"
    destination = BytesIO(sentinel)
    destination.seek(4)
    try:
        writer(document, destination, destination_format="solidworks.sldprt",
               overwrite=True, allow_carrier=False)
    except ValueError as fault:
        verify(destination.getvalue() == sentinel and destination.tell() == 4,
               "refusal mutated an existing SDK destination")
        return str(fault)
    raise ValueError("the existing annular source unexpectedly passed SDK writer admission")


def observe(root, temp, rec):
    from convert import open_document, write_document
    from convert.adapters.solidworks.Container.Container import SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import NativePartModel

    revision, source_path, pin = rec
    source = temp / Path(source_path).name
    source.write_bytes(blob(root, revision, source_path, pin))
    archive = SldprtArchive.open(source)
    model = NativePartModel(archive, None)
    projected, = model.operations

    full = open_document(source, strict=True)
    design = open_document(source, include_brep=False, strict=True)
    full_record, design_record = compact(full), compact(design)
    excluded = {"global_brep", "raw_payload_count"}
    verify({k: v for k, v in full_record.items() if k not in excluded}
           == {k: v for k, v in design_record.items() if k not in excluded},
           "design-only and full SDK ownership diverged")
    env = {**environ, "PYTHONPATH": str(root / "src")}
    command = [sys.executable, "-B", "-m", "convert"]
    decoded = run([*command, "decode", str(source)], cwd=root, env=env,
                  capture_output=True, check=True, timeout=90)
    cli = type(full).from_json(dumps(loads(decoded.stdout)["document"]))
    verify(compact(cli) == full_record, "CLI neutral decode differs from public SDK")
    dest = temp / f"{source.stem}-refused.SLDPRT"
    converted = run([*command, "convert", str(source), str(dest), "--json"],
                    cwd=root, env=env, capture_output=True, timeout=90)
    verify(converted.returncode != 0 and not dest.exists(),
           "CLI unexpectedly published an annular candidate")
    cli_fault = converted.stderr.decode("utf-8", errors="replace").strip()
    if not cli_fault:
        cli_fault = converted.stdout.decode("utf-8", errors="replace").strip()
    full_refusal = write_refusal(full, write_document)
    design_refusal = write_refusal(design, write_document)
    verify(full_refusal == design_refusal
           and full_refusal.startswith("SOLIDWORKS part text properties are unavailable for writing")
           and "NativeFeature records are not conversion-ready" in cli_fault,
           "public SDK or CLI refusal changed")

    streams = {}
    for name in ("Contents/Config-0", "Contents/Config-0-ResolvedFeatures",
                 "Contents/Config-0-ModelHeader", PARTITION, GHOST):
        raw = archive.streams.get(name)
        streams[name] = None if raw is None else {"bytes": len(raw), "sha256": digest(raw)}
    return {"source_revision": revision, "source_path": source_path, "source_sha256": pin,
            "streams": streams, "strict_full": full_record,
            "strict_design": {key: design_record[key] for key in sorted(excluded)},
            "typed_operation": {"kind": projected.kind, "angle_degrees": projected.angle_degrees,
                                "axis_source_kind": projected.axis_source_kind,
                                "axis_source_id": projected.axis_source_id},
            "sdk_full_and_design_refusal": full_refusal,
            "cli_decode_equal": True, "cli_convert_exit": converted.returncode,
            "cli_refusal": loads(cli_fault)["message"]}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--root", type=Path, required=True)
    options = parser.parse_args()
    root = options.root.resolve(strict=True)
    revision = check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    verify(AUDIT_REVISION == revision, "use the pinned source checkout")
    sys.path.insert(0, str(root / "src"))
    source_dir = Path(__file__).parent
    obligations = loads((source_dir / "AcceptanceObligations.json").read_bytes())
    frozen = loads((source_dir / "GeometryControlObligations.json").read_bytes())
    compare_intents(obligations, frozen["additional_observation_requests"])
    measurements = loads(blob(root, CAPTURE, P05 + "measurements.json",
                              "5125746e34d20af0896c334be63711e59f2d1b7f0beae8069a336bf6d269c9e1"))
    verify(measurements["executable_file_version"] == "34.4.1.1011", "native receipt build mismatch")
    with TemporaryDirectory(prefix="kit-annular-audit-") as directory:
        controls = {name: observe(root, Path(directory), row) for name, row in CONTROLS.items()}
    for name, degrees in (("historical_full_revolution", 360),
                          ("historical_quarter_revolution", 90)):
        observed = measurements["observations"]["reopened_files"][Path(CONTROLS[name][1]).name]
        native = {"volume_mm3": observed["volume_mm3"], "center_mm": observed["center_of_mass_mm"]}
        verify(equal_geometry(native, mass(2, 6, 12, degrees)), "historical native mass differs")
        controls[name]["historical_native_reopen"] = native
    print(dumps({"schema": "kit.research.solidworks.annular-public-admission.v1",
                 "code_revision": revision, "controls": controls,
                 "prospective_analytic_checks": 10 + len(frozen["additional_observation_requests"]),
                 "native_processes_started": 0, "kit_writer_candidate_observed": False},
                indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
