# SPDX-License-Identifier: MIT
"""Run the class resolver on finished real-part receipts, in disjoint cohorts."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from ClassIdentity import _source, identify_class
from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive

V8 = "Single Turbo Dual Overhead Cam V8 - KDP - 2024"
STREAM = "Contents/Config-0-ResolvedFeatures"
CONFIG = "Contents/Config-0"


def rows(value):
    return value.get("$tuple", []) if isinstance(value, dict) else []


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--cohort", choices=("training", "v8"), required=True)
    args = parser.parse_args()
    counts = defaultdict(Counter)
    contradictions = []
    selected = 0
    negative = None
    for path in sorted((args.run / "Output").glob("*/receipt.json")):
        receipt = json.loads(path.read_bytes())
        source = Path(receipt["source"])
        is_v8 = V8 in source.parts
        if is_v8 != (args.cohort == "v8"):
            continue
        raw = source.read_bytes()
        if sha256(raw).hexdigest() != receipt["sha256"]:
            raise ValueError("source hash differs from receipt")
        document_bytes = (path.parent / "document.json").read_bytes()
        if sha256(document_bytes).hexdigest() != receipt["document"]:
            raise ValueError("document hash differs from receipt")
        document = json.loads(document_bytes)
        selected += 1
        for step in rows(document.get("feature_timeline")):
            obj = (step.get("definition") or {}).get("object_data")
            if not isinstance(obj, dict) or "native_class" not in obj:
                continue
            label = obj.get("native_class") or None
            group = "known" if label else "unknown"
            native_type = (step.get("attributes") or {}).get("native_type") or "<missing>"
            identity = (step.get("attributes") or {}).get("native_object_id")
            spans = [span for span in rows((step.get("provenance") or {}).get("spans"))
                     if span.get("record_kind") == "feature-record"]
            span = spans[0] if len(spans) == 1 else None
            result = identify_class(raw, identity, span)
            key = "identified" if result["status"] == "identified" else "held:" + result["reason"]
            counts[(native_type, group)][key] += 1
            if label and result["status"] == "identified" and result["native_class"] != label:
                contradictions.append(dict(source=receipt["sha256"], native_type=native_type, owner=identity,
                                           expected=label, observed=result["native_class"]))
            if negative is None and args.cohort == "training" and result["status"] == "identified" and result["evidence"]["tag_kind"] == "classref":
                negative = (raw, identity, span, result["evidence"])
        print(f"{args.cohort}: {selected} parts", file=sys.stderr, flush=True)
    if not selected:
        raise ValueError("no selected receipts")
    negative_result = None
    additional_controls = None
    if args.cohort == "training":
        if negative is None:
            raise ValueError("no resolved class reference for negative control")
        raw, identity, span, evidence = negative
        archive = SldprtArchive.from_bytes(raw)
        streams = archive.streams
        data = bytearray(streams[STREAM])
        struct.pack_into("<H", data, evidence["tag_offset"], 0xfffe)
        streams[STREAM] = bytes(data)
        corrupted = BuildSldprt(streams, Template=raw)
        negative_result = identify_class(corrupted, identity, span)
        if negative_result["status"] != "held":
            raise ValueError("corrupted class reference was not held")
        _, _, roots, _ = _source(raw)
        earlier = [node.IndexValue for node, ev, err in roots.values()
                   if node is not None and err is None and ev["tag_offset"] < evidence["tag_offset"]
                   and type(node.IndexValue) is int and 0 < node.IndexValue < 0x7fff]
        if not earlier:
            raise ValueError("no earlier mapped object for wrong-kind control")
        data = bytearray(archive.require(STREAM))
        struct.pack_into("<H", data, evidence["tag_offset"], 0x8000 | earlier[0])
        streams[STREAM] = bytes(data)
        wrong_kind = identify_class(BuildSldprt(streams, Template=raw), identity, span)
        invalid_span = identify_class(raw, identity, dict(span, offset=2**40))
        wrong_owner = identify_class(raw, identity + 1000000, span)
        streams.pop(CONFIG, None)
        missing_map = identify_class(BuildSldprt(streams, Template=raw), identity, span)
        additional_controls = dict(non_class_reference=wrong_kind, invalid_span=invalid_span,
                                   wrong_owner=wrong_owner, missing_map=missing_map)
        if wrong_kind["reason"] != "non_class_reference" or any(
                result["status"] != "held" for result in additional_controls.values()):
            raise ValueError("a negative control was not held")
    report = dict(cohort=args.cohort, parts=selected,
                  counts={f"{kind}|{group}": dict(sorted(values.items()))
                          for (kind, group), values in sorted(counts.items())},
                  contradictions=contradictions, corrupted_reference=negative_result,
                  additional_controls=additional_controls)
    print(json.dumps(report, indent=2, sort_keys=True))
    if contradictions:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
