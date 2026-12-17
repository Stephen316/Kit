# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import owned_path
from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
from NativeAcceptance.CatalogueReadback.ExtrusionReadback import EXTRUSION_RECIPES
from NativeAcceptance.Records import ReadBytes, ReadJson
from Records import digest


def ReadCheckpoint(run, key, stock_pin):
    if len(key) != 64 or set(key) - set("0123456789abcdef"):
        raise ValueError("expected a SHA-256 checkpoint identity")
    directory = owned_path(run, "NativeCheckpoints")
    matches = list(directory.glob("*/" + key + ".json"))
    if len(matches) != 1:
        raise ValueError("native checkpoint missing or ambiguous")
    path = owned_path(run, matches[0].relative_to(run))
    checkpoint = ReadJson(path)
    if (digest(checkpoint) != key or checkpoint["binding_sha256"] != path.parent.name
            or checkpoint["schema"] != 1 or checkpoint["exhausted"] is not None
            or checkpoint["stock_control_sha256"] != stock_pin):
        raise ValueError("checkpoint, stock control or binding changed")
    capture = owned_path(run, checkpoint["capture"])
    parts = capture.relative_to(run).parts
    if len(parts) != 3 or parts[0] != "NativeAttempts" or parts[-1] != "Capture":
        raise ValueError("invalid native attempt location")
    pins = checkpoint["files"]

    def checked(relative):
        file = owned_path(capture, relative)
        data = ReadBytes(file)
        if sha256(data).hexdigest() != pins[file.relative_to(capture).as_posix()]:
            raise ValueError("changed native evidence: " + file.name)
        return file

    manifest = checked(checkpoint["group_manifest"])
    rows = ReadJson(manifest)["cases"]
    if len(rows) != 1 or len(checkpoint["outcomes"]) != 1:
        raise ValueError("requires a single-case desktop checkpoint")
    output = owned_path(capture, Path(rows[0]["output"]).relative_to(capture))
    config = checked(output.relative_to(capture) / "ConfiguredCase.json")
    case = ReadJson(config)
    recipe = case["recipe"]
    if (Path(rows[0]["configuration"]) != config or recipe not in {"P01", "P02", "P03", *EXTRUSION_RECIPES}
            or checkpoint["outcomes"] != {digest(case): None}):
        raise ValueError("unsupported or rejected capture")
    stock_paths = set()
    for phase in ("first", "second"):
        owner = ReadJson(checked(output.relative_to(capture) / (phase + "-owner.json")))
        native = ReadJson(checked(output.relative_to(capture) / (phase + "-native.json")))
        if owner["manifest_sha256"] != pins[manifest.name]:
            raise ValueError("phase owner does not match the group")
        before, after = native["healthy_control_before"], native["healthy_control_after"]
        if (before["open_status"] != {"errors": 0, "warnings": 0}
                or after["open_status"] != {"basis": "retained_readonly_control", "open_call_performed": False}
                or before["native_sha256"] != stock_pin or after["native_sha256"] != stock_pin):
            raise ValueError("missing clean stock control open and retained recheck")
        stock = []
        for item in native["retained_documents"]:
            archive = Path(item["path"])
            if archive.is_relative_to(capture):
                checked(archive.relative_to(capture))
            elif (item["sha256"] == stock_pin and archive.is_absolute()
                  and archive.parts[-5:] == ("re", "solidworks", "examples", ".SLDPRT", "example.SLDPRT")):
                stock.append(archive)
            else:
                raise ValueError("unexpected retained document")
        if len(stock) != 1:
            raise ValueError("expected the pinned stock control once per process")
        stock_paths.update(stock)
    if len(stock_paths) != 1:
        raise ValueError("the two native processes must use the same control")
    for file in ("measurements.json", "receipt.json", "first.json"):
        checked(output.relative_to(capture) / recipe / file)
    accepted = VerifySolid(case, output)
    measured = accepted["measurements"]
    archives = {}
    for entry in accepted["archives"]:
        path = checked(Path(entry["path"]).relative_to(capture))
        data = ReadBytes(path, 64 * 1024 * 1024)
        if sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError("archive changed before comparison")
        archives[path.name] = data
    if digest(measured["configured_case"]) != digest(case):
        raise ValueError("native measurement refers to another input")
    for name in pins:
        checked(name)
    return measured, archives, digest(case)
