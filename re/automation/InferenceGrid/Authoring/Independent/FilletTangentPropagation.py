# SPDX-License-Identifier: MIT
"""Read the constant-radius fillet propagation byte through its typed local owner."""
from dataclasses import replace
from functools import partial
from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import Struct, error as StructError, pack

from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField
from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
from convert.adapters.solidworks.Archive.Maps.MapSnapshot import MapSnapshot
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
from convert.adapters.solidworks.Container.Archive import ContainerMo, KClassTagBit
from convert.adapters.solidworks.Container.Format import KitResolvedStream
from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
from convert.adapters.solidworks.Core.Native import DecodeNative, ParseClasses
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from InferenceGrid.Authoring.Mirror.Decode import Items, Node
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from UpToPlaneEnd import GENERATION, OpenTypedPrefix, STREAM


# Fillet_c::Serialize stores f81c, f8e8, f930, the null f888 pointer,
# f8d4/f8d8/f8dc/f940/f934/f918, f920/f928, f93c/f944/f948 and null f810.
LOCAL_TAIL = Struct("<BIBHBBHIBIddBBBI")


def Context(archive, data, root, stop):
    prefix, count, _ = OpenTypedPrefix(archive, data, root)
    for _ in range(count):
        if prefix.Cursor.GetRemaining() == 0:
            break
        ReadNodeMut(prefix)
    Require(prefix.Cursor.GetOffset() == root, "fillet is outside the completed typed prefix")
    context, = prefix.BodyReader.args
    virtuals = {("Fillet_c", slot): target for (name, slot), target in context.VirtualValue.items()
                if name == "moExtrusion_c"}
    context = replace(context, LayoutsValue={**context.LayoutsValue,
                                          "Fillet_c": (NativeField("Base", "moBodyFeature_c"),)},
                      SchemasValue={**context.SchemasValue, "Fillet_c": (1,)},
                      VirtualValue={**context.VirtualValue, **virtuals})
    seed = prefix.MapValue.Snapshot()
    body = GraphReader(BinaryReader(data, root, stop), ArchiveMaps(seed.CounterValue, seed),
                       partial(ReadBodyMut, context))
    return ReadNodeMut(body), body


def LocalReader(data, start, stop, inherited):
    seed = inherited.MapValue.Snapshot()
    # The skipped bytes cannot create aliases of objects allocated in this local window.
    base = seed.CounterValue + len(data)
    local = MapSnapshot(base, seed.EntriesValue)
    return GraphReader(BinaryReader(data, start, stop), ArchiveMaps(base, local), inherited.BodyReader)


def TangentField(data, start, stop, inherited):
    index = inherited.MapValue.ClassLookup.get(RuntimeClass("suObList", 1))
    Require(index is not None and 0 < index < KClassTagBit - 1, "missing inherited fillet list class")
    tag = pack("<H", KClassTagBit | index)
    start = max(start + 5, 0)
    matches = []
    pos = data.find(tag, start, stop)
    while pos >= 0:
        if data[pos-5:pos] == b"\x00\x00\x00\x00\x01" and data[pos+2:pos+4] == b"\x00\x00":
            record = ReadNodeMut(LocalReader(data, pos, stop, inherited))
            if record is not None and not Items(Node(record, "suObList")):
                offset = record.EndOffset
                if offset + LOCAL_TAIL.size <= stop:
                    (flag, overflow, f930, help_point, f8d4, f8d8, f8dc, f940, f934, f918,
                     f920, f928, f93c, f944, f948, f810) = LOCAL_TAIL.unpack_from(data, offset)
                    if (overflow in (0, 1, 2) and all(isfinite(x) for x in (f920, f928))
                            and (f930, help_point, f8d4, f8d8, f8dc, f940, f934, f918, f93c, f944, f948, f810)
                            == (0, 0, 2, 2, 1, 0, 0, 0, 1, 0, 0, 0)):
                        matches.append((flag, pos, offset))
        pos = data.find(tag, pos + 2, stop)
    Require(len(matches) == 1, "fillet propagation list is missing or ambiguous")
    (flag, list_offset, offset), = matches
    Require(flag in (0, 1), "fillet propagation byte is outside the observed domain")
    return dict(value=bool(flag), class_name="Fillet_c", field="f81c", encoding="u8",
                stream=STREAM, offset=offset, length=1, preceding_list_offset=list_offset)


def Extract(raw, owner_id):
    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported SOLIDWORKS archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    Require(model.active_configuration_id == 0, "fillet propagation requires active Config-0")
    features = [f for f in model.features if f.object_id == owner_id]
    Require(len(features) == 1, "missing or ambiguous fillet owner")
    feature, = features
    start, stop = feature.native_offset, feature.native_end
    Require(feature.kind == "Fillet" and feature.class_name == "Fillet_c" and feature.native_stream == STREAM
            and type(start) is int and type(stop) is int and 0 < start < stop <= len(data)
            and stop - start <= 1024 * 1024, "outside the local constant-radius fillet scope")
    classes = ParseClasses(data)
    owner, = [c for c in classes if c.name == "Fillet_c" and c.offset + 6 + len(c.name) == start]
    node, inherited = Context(archive, data, owner.offset, stop)
    Require(NativeNodeId(node) == owner_id and ReadNativeName(node) == feature.name,
            "typed fillet base does not match the requested owner")
    radius, = [c for c in classes if c.name == "edgeRadiusObject_c" and node.EndOffset <= c.offset < stop]
    display, = [c for c in classes if c.name == "moDisplayRadialDim_c"
                and radius.offset + 6 + len(radius.name) == c.offset]
    face, = [c for c in classes if c.name == "moCompFace_c" and display.offset < c.offset < stop]
    radial = ReadNodeMut(LocalReader(data, display.offset, face.offset, inherited))
    row, = NativeRows(Node(radial, "moDisplayRadialDim_c")["f850"])
    handle = Node(row["o"], "moFeatureDimHandle_c")
    dimension = Node(handle["ff0"], "ThreeDRadiusDim_c")
    parameter = Node(dimension["f28"], "moLengthParameter_c")
    Require(radial.StartOffset == display.offset and radial.EndOffset < face.offset
            and handle["fe8"] is None and handle["f100"] is None
            and isfinite(parameter["f58"]) and parameter["f58"] > 0,
            "fillet has no independent local radial owner")
    field = TangentField(data, radial.EndOffset, face.offset, inherited)
    return dict(owner_id=owner_id, owner_name=feature.name,
                tangent_propagation=dict(field, owner_offset=owner.offset, owner_end=stop,
                                         radial_offset=radial.StartOffset, radial_end=radial.EndOffset))


def Project(path, source_sha256, owner_id):
    """Project a loader-backed field without admitting or qualifying a rule."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  registry_admission=False, native_acceptance="not_established")
    try:
        path = Path(path).absolute()
        raw = ReadBytes(path)
        Require(type(owner_id) is int and owner_id > 0 and sha256(raw).hexdigest() == source_sha256,
                "working fillet owner or source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(path) == raw, "working fillet source changed")
        return dict(result, status="provisional_tangent_propagation", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as exc:
        return dict(result, reason=str(exc)[:240])


def PlanChallenge(profile, registry_path, baseline):
    """Return three ledger-disjoint fillet switch requests for existing owner review."""
    from contextlib import closing
    import json
    import sqlite3
    from types import SimpleNamespace

    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from CaseEvidence import ControlTokens
    from ExperimentPlan import Admission, Normalize
    from ProgressCapture import Read, ValidateRequest, Worktree
    from Records import digest
    from VerifyRules import CheckFrozen

    config = Path(profile["config"]).resolve(strict=True)
    settings = Read(config, profile["sha256"])
    guard = config.parent
    status = guard / "Status.json"
    status_raw = ReadBytes(status)
    snapshot = sha256(status_raw).hexdigest()
    state = json.loads(status_raw)
    fields_path = guard / "FieldCycle.json"
    fields_raw = ReadBytes(fields_path)
    ctx = SimpleNamespace(config=settings, fields=json.loads(fields_raw), path=config, guard=guard,
                          output=Path(settings["output"]), snapshot=snapshot)
    capture = Path(settings["capture_root"]).resolve(strict=True)
    Worktree(capture, settings["capture_revision"])
    recipe = "fillet-constant"

    def Claims():
        return {p.name: ReadBytes(p) for p in (guard / "ProgressCapture").glob("*.json")}

    claims = Claims()
    registry_path = Path(registry_path).absolute()
    Require(registry_path.resolve(strict=True) == registry_path, "redirected exposure registry")
    route = "change tangent propagation independently of radius edits and display units"
    with closing(sqlite3.connect(registry_path.as_uri() + "?mode=ro", uri=True, isolation_level=None)) as db:
        version = db.execute("PRAGMA data_version").fetchone()
        raw, = db.execute("SELECT payload FROM frozen WHERE identity=?", (baseline,)).fetchone() or (None,)
        Require(raw is not None, "missing frozen tangent exposure baseline")
        frozen = json.loads(raw)
        Require(digest(frozen) == baseline and frozen["registry"]["snapshot"] == snapshot
                and Path(frozen["supervisor"]).parent == guard, "changed frozen tangent exposure baseline")
        CheckFrozen(frozen)
        used = {token for token, in db.execute("SELECT DISTINCT token FROM exposure")}
        exclusions = [json.loads(blob)["normalized"] for blob in claims.values()]
        for cohort in state["cohorts"]:
            plan = Read(Path(cohort["run"]) / "AuthoringPlan.json", cohort["hashes"]["AuthoringPlan.json"])
            exclusions.extend(s["case"] for s in plan["samples"].values() if s["application"] == "solidworks")
        for case in exclusions:
            if case["recipe"] == recipe:
                used.update(ControlTokens(case))
        results = []
        for variant in ("baseline", "tangent-chain-off", "baseline"):
            selected = None
            for millimetres in range(6237, 45000, 173):
                case = dict(recipe=recipe, parameters=dict(radius_mm=millimetres / 10000),
                            options=dict(variant=variant))
                normalized = ValidateSolid(case)
                tokens = ControlTokens(normalized)
                if used.isdisjoint(tokens):
                    selected = case, normalized, tokens
                    break
            if selected is None:
                break
            case, normalized, tokens = selected
            request = dict(case=case, snapshot=snapshot, discriminator=route)
            executable, feature = ValidateRequest(request)
            Require(executable == case and Normalize(ctx, case) == normalized,
                    "capture planner differs from the frozen tangent case")
            decision, reason = Admission(ctx, request, state)
            results.append(dict(feature=feature, case=case, tokens=sorted(tokens), normalized_sha256=digest(normalized),
                                status=decision, reason=reason,
                                pending_request=request if decision == "native_ready" else None,
                                prediction=variant == "baseline"))
            used.update(tokens)
        CheckFrozen(frozen)
        Require(db.execute("PRAGMA data_version").fetchone() == version and Claims() == claims
                and ReadBytes(status) == status_raw and ReadBytes(fields_path) == fields_raw
                and Read(config, profile["sha256"]) == settings, "tangent admission evidence changed")
    Worktree(capture, settings["capture_revision"])
    status_name = "proposed_inactive" if len(results) == 3 and all(r["pending_request"] for r in results) else "held"
    return dict(status=status_name, recipe=recipe, baseline=baseline, snapshot=snapshot, controls=results,
                topology_challenge="adjacent tangent selection requires a separate seed capability",
                capture_authorized=False, registry_admission=False, native_acceptance="not_established")
