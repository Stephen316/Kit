# SPDX-License-Identifier: MIT
"""Compare a sealed adjacent-tangent fixture to its saved typed switch."""

from collections import Counter
from hashlib import sha256
import json
from math import isfinite, pi
from pathlib import Path
from struct import error as StructError
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

from TangentFixtureDispatch import (
    AUTHOR, Canonical, Check, ERRORS, Existing, FILES, REOPEN, Record, REQUEST, Require, Scope, ValidateRequest, WriteNew,
)
from InferenceGrid.Authoring.ProgressCapture import Worktree
from NativeAcceptance.Records import ReadBytes
from TangentChainBoundary import Contrast as BoundaryContrast, Geometry as BoundaryGeometry, Readout as BoundaryReadout, SCHEMA as BOUNDARY_SCHEMA

NAME = "TangentChallengeFillet"
ARTIFACT = "TangentFixtureComparison.json"
SCHEMA = "kit-solidworks-tangent-fixture-comparison/1"


def Pinned(path, pin, limit=1024 * 1024):
    raw = ReadBytes(Canonical(path), limit)
    Require(sha256(raw).hexdigest() == pin, f"tangent fixture comparison input changed: {path.name}")
    return raw


def CheckReader(root, reader):
    Worktree(root, reader["revision"])
    Pinned(root / "re/automation/Corpus.json", reader["manifest_sha256"], 16 * 1024 * 1024)


def Finite(value):
    return type(value) in (int, float) and abs(value) <= 1e15 and isfinite(value)


def Point(value):
    return isinstance(value, list) and len(value) == 3 and all(Finite(v) for v in value)


def StockControls(author, reopen):
    observations = [receipt[key] for receipt in (author, reopen)
                    for key in ("healthy_control_before", "healthy_control_after")]
    first = observations[0]
    for row in observations:
        Require(row["native_sha256"] == first["native_sha256"] and row["body_count"] == 1
                and Finite(row["volume_mm3"]) and row["volume_mm3"] > 0 and Point(row["center_of_mass_mm"]),
                "tangent fixture healthy control observations changed")
    for left, right in ((0, 1), (2, 3), (0, 2)):
        before, after = observations[left], observations[right]
        volume = before["volume_mm3"]
        Require(abs(volume - after["volume_mm3"]) <= max(1e-7, volume * 1e-10)
                and all(abs(a - b) <= 1e-7 for a, b in zip(before["center_of_mass_mm"], after["center_of_mass_mm"], strict=True)),
                "tangent fixture healthy control observations changed")
    return first["native_sha256"]


def MatchesEdge(points, endpoints):
    return isinstance(points, list) and len(points) == 2 and all(Point(p) for p in points) and any(
        all(abs(a - b) <= 1e-9 for point, expected in zip(order, endpoints, strict=True)
            for a, b in zip(point, expected, strict=True)) for order in (points, points[::-1])
    )


def NativeGeometry(row, requested, expected):
    opening = row["open_status"]
    Require(opening["errors"] == 0 and opening["warnings"] in (0, 2) and row["body_count"] == 1
            and Finite(row["volume_mm3"]) and row["volume_mm3"] > 0 and Point(row["center_of_mass_mm"]),
            "tangent fixture reopened geometry measurements are unhealthy")
    tree = row["feature_tree"]
    seed, = [feature for feature in tree if feature["name"] == "TangentSeed"]
    Require(seed["error_code"] == 0 and seed["warning"] is False and seed["suppressed"] is False,
            "tangent fixture reopen lost the seed boss")
    fillets = [feature for feature in tree if feature["type"] == "Fillet"]
    if expected is None:
        width, height, depth, corner = (requested[key] for key in ("width_mm", "height_mm", "depth_mm", "corner_radius_mm"))
        seed_volume = BoundaryGeometry(requested)["seed_volume_mm3"] if requested.get("schema") == BOUNDARY_SCHEMA else (
            width * height - corner * corner * (1 - pi / 4)) * depth
        Require(not fillets and "tangent_propagation" not in row and abs(row["volume_mm3"] - seed_volume) < 1e-4,
                "tangent fixture seed has a fillet or changed volume")
    else:
        fillet, = fillets
        Require(fillet["name"] == NAME and fillet["error_code"] == 0 and fillet["warning"] is False
                and fillet["suppressed"] is False and row["tangent_propagation"] is expected,
                "tangent fixture reopen changed its active fillet or switch")
        radius = row["radius_m"]
        Require(Finite(radius) and abs(radius - requested["fillet_radius_mm"] / 1000) < 1e-9,
                "tangent fixture reopen changed the radius")
        width, height, depth, corner = (requested[key] / 1000 for key in ("width_mm", "height_mm", "depth_mm", "corner_radius_mm"))
        endpoints = ((width, 0, depth), (width, height - corner, depth))
        Require(sum(MatchesEdge(points, endpoints) for points in row["reopened_edges_m"]) == 1,
                "tangent fixture reopen lost the authored seed edge")
    witnesses = row["surface_witnesses"]
    Require(witnesses and all(Finite(face["area_mm2"]) and face["area_mm2"] > 0
                              and len(face["bounds_m"]) == 6 and all(Finite(v) for v in face["bounds_m"])
                              for face in witnesses), "tangent fixture reopen is missing surface witnesses")
    tally = Counter(face["kind"] for face in witnesses)
    boundary = requested.get("schema") == BOUNDARY_SCHEMA
    torus_count = tally["torus"] + (tally["corner-torus"] if boundary else 0)
    expected_tally = dict(authored_blends=tally["authored-blend"], continuation_blends=tally["continuation-blend"], torus_count=torus_count)
    Require(all(type(row[key]) is int and row[key] == value for key, value in expected_tally.items()),
            "tangent fixture surface tally changed")
    result = {key: row[key] for key in ("volume_mm3", "center_of_mass_mm", *expected_tally)}
    if boundary:
        result.update(BoundaryReadout(row, requested, expected))
    return result


def GeometryContrast(seed, off, on):
    seed_loss = seed["volume_mm3"] - off["volume_mm3"]
    extra_loss = off["volume_mm3"] - on["volume_mm3"]
    surfaces = (off["authored_blends"] > 0 and on["authored_blends"] > 0
                and off["continuation_blends"] == 0 and on["continuation_blends"] > 0
                and on["torus_count"] > off["torus_count"])
    incremental = seed["volume_mm3"] > off["volume_mm3"] + 1e-5 and off["volume_mm3"] > on["volume_mm3"] + 1e-5
    return dict(seed_to_off_volume_mm3=seed_loss, off_to_on_volume_mm3=extra_loss,
                adjacent_surfaces_distinguished=surfaces, distinguished=incremental and surfaces)


def ReadTyped(raw, expected_name):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative
    from FilletTangentPropagation import Extract, STREAM

    archive = SldprtArchive.from_bytes(raw)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), archive.require(STREAM),
                         Display=ParseDisplay(archive.get(KInformationStream)))
    Require(model.active_configuration_id == 0, "tangent fixture comparison requires active Config-0")
    owners = [feature for feature in model.features if feature.kind == "Fillet"]
    if expected_name is None:
        Require(not owners, "tangent fixture seed has a saved fillet owner")
        return None
    Require(len(owners) == 1 and owners[0].name == expected_name and owners[0].class_name == "Fillet_c",
            "tangent fixture does not have the exact saved fillet owner")
    return Extract(raw, owners[0].object_id)


def Compare(profile, snapshot, request_sha256, report_sha256, reader, build):
    scope = Scope(profile, snapshot)
    _, _, _, output, claims, revision = scope
    capture = Existing(claims, output, profile, snapshot, request_sha256)
    Require(capture["report_sha256"] == report_sha256 and capture["author"]["build"] == build,
            "tangent fixture comparison capture or build pin changed")
    requested = Pinned(output / REQUEST, request_sha256)
    ValidateRequest(requested)
    requested = json.loads(requested)
    author_pin = capture["author"]["receipt_sha256"]
    reopen_pin = capture["reopen"]["receipt_sha256"]
    author = json.loads(Pinned(output / AUTHOR, author_pin))
    reopen = json.loads(Pinned(output / REOPEN, reopen_pin))
    stock = StockControls(author, reopen)
    root = Canonical(reader["root"])
    CheckReader(root, reader)
    sys.path.insert(0, str(root / "src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root / "src"), "tangent fixture uses a different reader checkout")
    rows = []
    for name, saved, native, expected in zip(FILES, author["saves"], reopen["observations"], (None, False, True), strict=True):
        geometry = NativeGeometry(native, requested, expected)
        raw = Pinned(output / name, saved["sha256"], 64 * 1024 * 1024)
        row = dict(file=name, source_sha256=saved["sha256"], readback=expected, native_geometry=geometry)
        try:
            typed = ReadTyped(raw, NAME if expected is not None else None)
            row["typed_owner"] = typed
            value = None if typed is None else typed["tangent_propagation"]["value"]
            row["typed_agreement"] = value is expected
        except (ValueError, KeyError, TypeError, OSError, StructError) as error:
            row.update(typed_agreement=False, reason=str(error)[:240])
        rows.append(row)
    score = BoundaryContrast if requested.get("schema") == BOUNDARY_SCHEMA else GeometryContrast
    contrast = score(*(row["native_geometry"] for row in rows))
    Require(contrast["distinguished"] is (reopen["status"] == "measured_discriminator")
            and (reopen["reason"] is None if contrast["distinguished"] else bool(reopen["reason"])),
            "tangent fixture native geometry differs from its sealed disposition")
    CheckReader(root, reader)
    Check(profile, snapshot, scope)
    Require(Existing(claims, output, profile, snapshot, request_sha256) == capture,
            "tangent fixture seal changed during comparison")
    typed = all(row["typed_agreement"] for row in rows)
    reason = ("saved typed switch or seed owner disagrees with fresh native readback" if not typed else reopen["reason"])
    return dict(schema=SCHEMA, status="measured_tangent_agreement" if typed and contrast["distinguished"] else "held",
                reason=reason, build=build, snapshot=snapshot, capture_revision=revision, reader=reader,
                request_sha256=request_sha256, native_report_sha256=report_sha256, author_sha256=author_pin,
                reopen_sha256=reopen_pin, healthy_control_sha256=stock, observations=rows, contrast=contrast,
                capture_authorized=False, registry_admission=False, native_acceptance="not_established")


def Attach(run, profile, snapshot, request_sha256, capture, reader, build, proposal_sha256, *, artifact=ARTIFACT):
    report_pin = capture["report_sha256"]
    payload = (profile, snapshot, request_sha256, report_pin, reader, build)
    child = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve())],
                           input=Record(payload), capture_output=True, timeout=180)
    if child.returncode:
        message = child.stderr.decode(errors="replace").strip().splitlines()
        raise ValueError(message[-1][:300] if message else "tangent fixture comparison process failed")
    compared = json.loads(child.stdout)
    Require(compared["schema"] == SCHEMA and compared["native_report_sha256"] == report_pin
            and compared["request_sha256"] == request_sha256 and compared["reader"] == reader
            and compared["build"] == build and compared["snapshot"] == snapshot
            and compared["status"] in ("held", "measured_tangent_agreement")
            and compared["capture_authorized"] is False and compared["registry_admission"] is False
            and compared["native_acceptance"] == "not_established", "tangent fixture comparison scope changed")
    raw = Record(dict(compared, proposal_sha256=proposal_sha256))
    path = run / artifact
    try:
        WriteNew(path, raw)
    except FileExistsError:
        Require(ReadBytes(path, 1024 * 1024) == raw, "working tangent fixture comparison changed")
    return dict(status=compared["status"], reason=compared["reason"], artifact=path.name,
                sha256=sha256(raw).hexdigest(), native_report_sha256=report_pin)


if __name__ == "__main__":
    try:
        print(Record(Compare(*json.load(sys.stdin))).decode(), end="")
    except ERRORS as error:
        sys.exit(f"tangent fixture comparison refused: {error}")
