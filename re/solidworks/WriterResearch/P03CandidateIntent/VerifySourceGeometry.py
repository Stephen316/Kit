"""Compare the saved and feature-derived B-reps outside the P03 design graph."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "re/automation"), str(ROOT)]

from NativeAcceptance.CompareDocument import SemanticEqual, UnorderedEqual
from NativeAcceptance.NeutralBrep import NeutralBrep
from NativeAcceptance.NeutralSemantics import Vector
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Solidworks.Core.SolidworksLocalBodyTests import (
    RingPoints,
    ShellMeasures,
)

FIXTURE = ROOT / "re/solidworks/Fixtures/ConstrainedBossSourceOrder/Manifest.json"
COUNTS = (
    "curves",
    "pcurves",
    "surfaces",
    "vertices",
    "edges",
    "coedges",
    "loops",
    "wires",
    "faces",
    "face_uses",
    "shells",
    "shell_uses",
    "regions",
    "bodies",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_document(path, expected):
    payload = path.read_bytes()
    if digest(payload) != expected:
        raise ValueError(f"SDK projection hash differs: {path.name}")
    document = CadDocument.from_json(payload.decode("utf-8"))
    document.assert_valid()
    return document


def oriented_boundary(model):
    (shell,) = model.shells
    (shell_use,) = model.shell_uses
    (region,) = model.regions
    if not shell.closed or not region.solid:
        raise ValueError("P03 geometry requires a closed solid")
    uses = {item.id: item for item in model.face_uses}
    faces = {item.id: item for item in model.faces}
    surfaces = {item.id: item for item in model.surfaces}
    loops = {item.id: item for item in model.loops}
    directed_edges = Counter()
    oriented = []
    stored_sense = []
    for key in shell.face_use_ids:
        use = uses[key]
        face = faces[use.face_id]
        surface = surfaces[face.surface_id]
        reversed_sense = use.reversed ^ (not face.same_sense) ^ shell_use.reversed
        normal = tuple(
            ((-value if reversed_sense else value) or 0)
            for value in Vector(surface.normal)
        )
        offset = sum(a * b for a, b in zip(normal, Vector(surface.origin), strict=True))
        ring_rows = []
        for loop_id in face.loop_ids:
            loop = loops[loop_id]
            ring = tuple(
                tuple(value or 0 for value in Vector(point))
                for point in RingPoints(model, loop)
            )
            ordered = ring[1:] + ring[:1]
            directed_edges.update(zip(ring, ordered, strict=True))
            canonical = min(ring[index:] + ring[:index] for index in range(len(ring)))
            ring_rows.append((loop.outer, canonical))
        oriented.append((normal, offset or 0, tuple(sorted(ring_rows))))
        stored_sense.append(
            (normal, offset or 0, face.same_sense, use.reversed, shell_use.reversed)
        )
    if len(directed_edges) != len(model.coedges) or any(
        count != 1 or directed_edges[(end, start)] != 1
        for (start, end), count in directed_edges.items()
    ):
        raise ValueError("P03 geometry requires exactly two opposite coedges per edge")
    return sorted(oriented), sorted(stored_sense)


def observed(document):
    gaps = []
    geometry, centroid = NeutralBrep(document, gaps)
    if gaps or geometry is None or centroid is None or document.brep is None:
        raise ValueError(f"incomplete bounded geometry: {gaps}")
    volume, area, center = ShellMeasures(document.brep)
    if tuple(centroid) != center:
        raise ValueError("independent centroid calculations disagree")
    boundary, stored_sense = oriented_boundary(document.brep)
    return geometry, {
        "counts": {name: len(getattr(document.brep, name)) for name in COUNTS},
        "oriented_boundary": boundary,
        "stored_face_sense": stored_sense,
        "volume_mm3": volume,
        "area_mm2": area,
        "center_mm": center,
    }


def compare(manifest_path, manifest_sha256):
    payload = manifest_path.read_bytes()
    if digest(payload) != manifest_sha256:
        raise ValueError("graph manifest hash differs")
    manifest = json.loads(payload)
    pins = manifest["files"]
    fixture_payload = FIXTURE.read_bytes()
    fixture = json.loads(fixture_payload)
    source = load_document(
        manifest_path.with_name("SourceFull.json"), pins["SourceFull.json"]
    )
    candidate = load_document(
        manifest_path.with_name("CandidateFull.json"), pins["CandidateFull.json"]
    )
    if (
        source.source.sha256
        != manifest["specimens"]["P03-solidworks-baseline-a.SLDPRT"]
    ):
        raise ValueError("full source projection has another archive owner")
    if (
        candidate.source.sha256 != fixture["archive_sha256"]
        or candidate.source.sha256 != manifest["specimens"]["SourceOrder.SLDPRT"]
    ):
        raise ValueError("full candidate projection has another archive owner")
    left, first = observed(source)
    right, second = observed(candidate)
    native = fixture["native_geometry"]
    native_vertices = native["vertices_mm"]
    native_edges = [
        {"kind": "line", "start_mm": native_vertices[a], "end_mm": native_vertices[b]}
        for a, b in native["linear_edge_vertex_indices"]
    ]
    matches = {
        name: UnorderedEqual(left[name], right[name], unique=True) for name in left
    }
    matches["complete_planar_inventory"] = SemanticEqual(left, right)
    matches["solid_metrics_and_oriented_boundary"] = all(
        first[name] == second[name] for name in first if name != "stored_face_sense"
    )
    for name in ("volume_mm3", "area_mm2", "center_mm"):
        matches["native_" + name] = SemanticEqual(first[name], native[name])
    matches["native_vertex_and_edge_inventory"] = UnorderedEqual(
        left["vertices_mm"], native_vertices, unique=True
    ) and UnorderedEqual(left["edges"], native_edges, unique=True)
    return {
        "schema": "kit.research.solidworks.p03-source-geometry.v1",
        "sdk_revision": manifest["sdk_revision"],
        "graph_manifest_sha256": manifest_sha256,
        "native_geometry_manifest_sha256": digest(fixture_payload),
        "native_candidate_record_sha256": fixture["native_candidate_record_sha256"],
        "geometry_implementation_sha256": {
            name: digest((ROOT / path).read_bytes())
            for name, path in {
                "neutral_brep": "re/automation/NativeAcceptance/NeutralBrep.py",
                "geometry_matcher": "re/automation/NativeAcceptance/CompareDocument.py",
                "shell_measures": "tests/Convert/Solidworks/Core/SolidworksLocalBodyTests.py",
            }.items()
        },
        "sdk_sha256": {
            name: pins[name] for name in ("SourceFull.json", "CandidateFull.json")
        },
        "matches": matches,
        "source": first,
        "candidate": second,
        "native_lifecycle_measured_by_this_check": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph-manifest", type=Path, required=True)
    parser.add_argument("--graph-manifest-sha256", required=True)
    options = parser.parse_args()
    try:
        result = compare(options.graph_manifest, options.graph_manifest_sha256)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0 if all(result["matches"].values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
