import argparse
import hashlib
import json
import struct
from pathlib import Path


MODEL = "sldmodu.dll"
KERNEL = "sldgcu.dll"
MODULES = {
    MODEL: "2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99",
    KERNEL: "797f81cba7080ea6edd37eca36abeaa9a2c0539f9319b980b92abc5a875edf24",
}
VERIFIER_SHA256 = "8580bf461e0d2c146f5b93414b991c1d466d9f77a6acc36c08f12cbcbb318fa9"
FUNCTIONS = (
    (MODEL, "LoadExternalBodies", 0x4C23BC80, None),
    (MODEL, "ReplaceBody", 0x4C1CCC30, None),
    (MODEL, "SetAtomBody", 0x4BCFA490, None),
    (MODEL, "ResolvePMarkAndBodies", 0x4C334ED0, None),
    (MODEL, "GetFeaturePMark", 0x4B706910, 0x4B70692D),
    (MODEL, "SerializePMarkRecord", 0x4BB19B30, None),
    (MODEL, "SerializeSketchBlockManager", 0x4C908D90, None),
    (MODEL, "SerializeLightweightConcept", 0x4C1783A0, None),
    (MODEL, "SerializeLightweightNode", 0x4C1789E0, None),
    (MODEL, "SerializeSimpleSurfIdRep", 0x4BBA9930, None),
    (KERNEL, "GetKernelBodyAtomId", 0x438AEC40, None),
    (KERNEL, "GetKernelLastModifierId", 0x438B05C0, 0x438B05C5),
    (KERNEL, "LoadPartitionFromStorage", 0x439B88F0, None),
)
CALLS = (
    ("Collect actual feature output atoms", 0x4C23C781, 0x4B706030, None),
    ("Read body atom before indexed replacement", 0x4C23C8BD, 0x4CD35788, "?getAtomId@gcBody_w"),
    ("Replace selected body with available atom-feature index", 0x4C23C95D, 0x4C1CCC30, None),
    ("Read initial replacement body atom ID", 0x4C1CCCD4, 0x4CD35788, "?getAtomId@gcBody_w"),
    ("Select feature first output atom", 0x4C1CD05F, 0x4B705070, None),
    ("Read body atom ID on indexed output path", 0x4C1CD088, 0x4CD35788, "?getAtomId@gcBody_w"),
    ("Resolve actual atom through atom manager", 0x4C1CD09F, 0x4BCF1FD0, None),
    ("Collect actual output objects for membership test", 0x4C1CD0C7, 0x4B706030, None),
    ("Attach selected body and producer to atom", 0x4C1CD21F, 0x4BCFA490, None),
    ("Write body atom ID", 0x4BCFA4C9, 0x4CD356D8, "?setAtomId@gcBody_w"),
    ("Write body last modifier ID", 0x4BCFA4E0, 0x4CD36EC8, "?setLastModifyingFeatureID@gcBody_w"),
    ("Enumerate selected partition marks", 0x4C3356FA, 0x4CD34748, "?getPMarks@gcPartition_w"),
    ("Read actual partition mark ID", 0x4C335749, 0x4CD356F8, "?getId@gcPMark_w"),
    ("Get live mark ID for save", 0x4BB19B75, 0x4CD356F8, "?getId@gcPMark_w"),
    ("Serialize inherited feature", 0x4C908DB7, 0x4BB10D90, None),
    ("Serialize inherited node before concept children", 0x4C1783C3, 0x4C1789E0, None),
)
SERIALIZERS = (
    ("moPMarkRecord_c", 0x4D359500, 0x29FD348, 0x4D17B928, 0x4BB19B30),
    ("moSimpleSurfIdRep_c", 0x4D32FA50, 0x29F1E20, 0x4CF665B0, 0x4BBA9930),
    ("moSketchBlockMgr_c", 0x4D373328, 0x2A050D0, 0x4D25E258, 0x4C908D90),
)


def image_reader(source):
    script = source.read_bytes()
    if hashlib.sha256(script).hexdigest() != VERIFIER_SHA256:
        raise ValueError("Original-image verifier digest differs")
    namespace = {"__name__": "pinned_pe_verifier"}
    exec(compile(script, str(source), "exec"), namespace)
    return namespace["Image"]


def span(images, module, start, end):
    data = images[module].read(start, end)
    return {
        "module": module, "start": hex(start), "end_exclusive": hex(end),
        "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
    }


def function_span(images, module, name, start, leaf_end):
    image = images[module]
    rva = start - image.base
    records = {row[0]: row for row in image.functions}
    if leaf_end is None:
        root = image.root(records[rva])
        group = sorted(row for row in image.functions if image.root(row) == root)
        end = image.base + max(row[1] for row in group)
    else:
        if any(a <= rva < b for a, b, _ in image.functions):
            raise ValueError(f"{name} unexpectedly has unwind metadata")
        group = []
        end = leaf_end
    fragments = [
        dict(span(images, module, image.base + start_rva, image.base + end_rva), unwind_rva=hex(unwind))
        for start_rva, end_rva, unwind in group
    ]
    return dict(span(images, module, start, end), name=name, unwind_fragments=fragments)


def call_spans(images):
    image = images[MODEL]
    known_imports = image.imports()
    windows = []
    imports = {}
    for label, start, target, symbol in CALLS:
        opcode = b"\xe8" if symbol is None else b"\xff\x15"
        end = start + len(opcode) + 4
        data = image.read(start, end)
        displacement, = struct.unpack_from("<i", data, len(opcode))
        if not data.startswith(opcode) or end + displacement != target:
            raise ValueError(f"{label} call boundary differs")
        windows.append(dict(span(images, MODEL, start, end), name=label, target=hex(target)))
        if symbol is not None:
            entry = known_imports[hex(target)]
            if entry["module"].lower() != KERNEL or not entry["name"].startswith(symbol + "@@"):
                raise ValueError(f"{label} imports an unexpected method")
            imports[target] = dict(entry, source_module=MODEL, iat=hex(target))
    return windows, list(imports.values())


def serializer_spans(images):
    image = images[MODEL]
    windows = []
    cells = []
    for class_name, locator, type_rva, table, serializer in SERIALIZERS:
        signature, offset, _, actual_type, _, own_rva = struct.unpack(
            "<6I", image.read(locator, locator + 24)
        )
        type_text = (f".?AV{class_name}@@" + "\0").encode("ascii")
        type_start = image.base + type_rva + 16
        slot = table + 0x28
        locator_pointer, = struct.unpack("<Q", image.read(table - 8, table))
        function_pointer, = struct.unpack("<Q", image.read(slot, slot + 8))
        if (signature, offset, actual_type, own_rva) != (1, 0, type_rva, locator - image.base):
            raise ValueError(f"{class_name} complete object locator differs")
        if image.read(type_start, type_start + len(type_text)) != type_text:
            raise ValueError(f"{class_name} type descriptor differs")
        if (locator_pointer, function_pointer) != (locator, serializer):
            raise ValueError(f"{class_name} serializer slot differs")
        windows.extend((
            dict(span(images, MODEL, locator, locator + 24), name=class_name + " object locator"),
            dict(span(images, MODEL, table - 8, table), name=class_name + " locator reference"),
            dict(span(images, MODEL, type_start, type_start + len(type_text)), name=class_name + " type name"),
        ))
        cells.append({
            "name": class_name, "module": MODEL, "vtable": hex(table),
            "slot": "0x28", "cell": hex(slot), "target": hex(serializer),
        })
    return windows, cells


def main():
    parser = argparse.ArgumentParser(description="Record selected SOLIDWORKS saved-body loader metadata.")
    parser.add_argument("--bin-directory", type=Path, required=True)
    parser.add_argument("--source-verifier", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    image = image_reader(args.source_verifier)
    images = {name: image(args.bin_directory / name, digest) for name, digest in MODULES.items()}
    instructions, imports = call_spans(images)
    data, cells = serializer_spans(images)
    record = {
        "schema": "saved-body-loader-source-anchors/v1", "release": "34.4.1.1011",
        "task": "SWARM-SW-P03-SAVED-BODY-LOADER", "owner": "sw_semantic_reader", "delivery_pr": 440,
        "modules": [{"name": name, "sha256": digest} for name, digest in MODULES.items()],
        "functions": [function_span(images, *row) for row in FUNCTIONS],
        "instruction_windows": instructions, "data_windows": data,
        "imports": imports, "vtable_cells": cells,
        "scope_limit": "Static original-image anchors. Live branch selection, warm lineage, and save-time transmission remain open.",
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(json.dumps(record, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
