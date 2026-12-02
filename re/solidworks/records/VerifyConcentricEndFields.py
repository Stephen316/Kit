import argparse
import hashlib
import json
from pathlib import Path
from struct import unpack
from VerifyConcentricSketchOwnership import CASES, native_targets, pinned, require
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures

NAMES = ("baseline.SLDPRT", "unchanged-rebuilt.SLDPRT", "edit-outer_radius_mm.SLDPRT",
         "edit-inner_radius_mm.SLDPRT", "edit-depth_mm.SLDPRT", "final-restored.SLDPRT")


def row(raw):
    archive = SldprtArchive.from_bytes(raw)
    link = ReadNativeLink(archive, 0, ReadSource=True)
    require(link.ResolvedValue.ReportValue["completed"], "the source graph did not close")
    roots = IndexFeatures(link)
    (feature,) = (node for node in roots.values() if node.ClassValue.NameValue == "moExtrusion_c")
    owner = ReadExtrude(link, feature, roots)
    end = owner.EndValue
    stream = archive.require(link.StreamName)
    mark = feature.FieldsValue["f3d0"]
    result = {
        "archive": hashlib.sha256(raw).hexdigest(),
        "resolved": hashlib.sha256(stream).hexdigest(),
        "profile": owner.ProfileValue.FieldsValue["f08"],
        "boss": feature.FieldsValue["f08"],
        "depth_metres": owner.DepthValue.Parameter.FieldsValue["f58"].hex(),
        "end_record": (end.IndexValue, end.StartOffset, end.EndOffset),
        "end_words_span": (end.EndOffset - 20, end.EndOffset),
        "end_words": tuple(end.FieldsValue[key] for key in ("f148", "f14c", "f150", "f154", "f158")),
        "merge_request": end.FieldsValue["f128"],
        "mark": (mark.IndexValue, mark.FieldsValue["f18"]),
    }
    require(all(type(word) is int for word in result["end_words"]), "end term is not a typed int")
    require(result["end_words"] == unpack("<5i", stream[end.EndOffset - 20:end.EndOffset]),
            "the typed end fields do not own the last five signed words of the reached record")
    return result


def read_case(root, case):
    native_targets(root, case)
    proof = json.loads(pinned(root / "VerifiedNativeWitness.json", case["witness"]))
    require(set(proof["archives"]) == set(NAMES), "witness does not own every edit archive")
    output = {}
    for name in NAMES:
        archive = pinned(root / "Capture" / name, proof["archives"][name]["sha256"])
        output[name] = row(archive)
    return output


def main():
    parser = argparse.ArgumentParser(description="Compare signed native annular end fields across verified lifecycle archives")
    parser.add_argument("--native-root", type=Path, required=True)
    args = parser.parse_args()
    output = {label: read_case(args.native_root / f"Concentric{label}Dd53f8a7Checked", case)
              for label, case in CASES.items()}
    for label, cases in output.items():
        baseline = cases[NAMES[0]]
        require(all(cases[name]["depth_metres"] == baseline["depth_metres"] for name in NAMES if name != "edit-depth_mm.SLDPRT"),
                f"{label} unchanged/restored depth changed")
        require(cases["edit-depth_mm.SLDPRT"]["depth_metres"] != baseline["depth_metres"],
                f"{label} depth edit did not change its live parameter")
        require(all(value["merge_request"] == 0 for value in cases.values()),
                f"{label} prior witness did not control the raw merge request")
        require(all(value["end_words"] == baseline["end_words"] for value in cases.values()),
                f"{label} end words changed within the measured lifecycle")
    discovery = output["Discovery"][NAMES[0]]
    holdout = output["Holdout"][NAMES[0]]
    differing = [field for field, a, b in zip(("f148", "f14c", "f150", "f154", "f158"),
                                              discovery["end_words"], holdout["end_words"], strict=True) if a != b]
    require(differing == ["f154"], "the cross-document signed-field contrast changed")
    print(json.dumps({"cases": output, "cross_document_difference": differing}, sort_keys=True))


if __name__ == "__main__":
    main()
