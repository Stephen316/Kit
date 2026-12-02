"""Verify independently authored Boss geometry and contrast the disclosed warm partition."""

import argparse
from dataclasses import replace
import json
from math import ulp
from pathlib import Path
import subprocess
import sys

from VerifySketchGeometry import digest, require
from AnnularTerminalGeometry import build_annular_terminal_geometry
from ProfileFraming import PrincipalSupport
from SketchGeometry import AnnularGeometry
from VerifyBlindBossRecords import make_model
from VerifyRadialValues import reject
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Config.RootLayout import KConfigGen


def author(center, outer, inner, depth):
    profile = AnnularGeometry(center, outer, inner)
    intent = make_model(71, 52, "Bored band", "Depth", depth, 101, profile)
    part = ArchiveNode(RuntimeClass("moPart_c", 1), {})
    front = ArchiveNode(RuntimeClass("moRefPlane_c", 1), {"f08": 2})
    intent.profile.FieldsValue.update(owner=part, datum=front)
    return intent, PrincipalSupport(intent.profile, front, part, 1, 1)


def compile_geometry(reader, model):
    intent, support = author(*model)
    wire = build_annular_terminal_geometry(reader, KConfigGen, intent, support, intent.output_atom)
    require(wire.boss is intent and wire.atom is intent.output_atom, "the returned geometry lost its actual Boss atom")
    (x, y), outer, inner, depth = model
    expected = [[[x, y, z], [0, 0, cap], radius, wall] for z, cap in ((0.0, -1), (depth / 1000, 1))
                for radius, wall in ((inner, -1), (outer, 1))]
    assert_rims(wire.wire["rims"], expected)
    require(sum(wire.wire["kinds"].values()) == 37 and wire.wire["body_index"] == 1,
            "expected one local analytic body with 37 resident cells")
    return wire


def assert_rims(actual, expected):
    for (center, normal, radius, wall), (other, target, reference, sign) in zip(actual, expected, strict=True):
        require(normal == target and wall == sign, "cap direction or signed bore ownership differs")
        for value, comparison in zip((*center, radius), (*other, reference), strict=True):
            require(abs(value - comparison) <= max(ulp(value), ulp(comparison)),
                    "kernel centre, radius or depth differs by more than one binary64 step")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--d19", type=Path, required=True)
    args = parser.parse_args()
    d19_settings = ((0.005371, -0.007193), 0.023719, 0.011137, 11.731)
    model = ((-0.013625, 0.006125), 0.0195, 0.00825, 17.375)
    moved = ((0.002875, -0.0105), *model[1:])
    bored = (*model[:2], 0.009375, model[3])
    raised = (*model[:3], 18.625)
    cases = {name: compile_geometry(args.reader, settings) for name, settings in
             (("discovery-reconstruction", d19_settings), ("authored", model), ("centre", moved),
              ("radius", bored), ("depth", raised))}
    made = cases["authored"]
    require(made.local_payload == compile_geometry(args.reader, model).local_payload,
            "repeat independent authored geometry changed bytes")
    require(len({case.local_payload for case in cases.values()}) == len(cases),
            "an exact single-edit geometry comparison did not change wire bytes")
    intent, support = author(*model)
    foreign, foreign_support = author(*model)
    for wrong_support in (foreign_support, replace(support, datum=foreign_support.datum),
                          replace(support, part=foreign_support.part), None):
        reject(lambda: build_annular_terminal_geometry(args.reader, KConfigGen, intent, wrong_support,
                                                       intent.output_atom), "actual local Front-plane support")
    for wrong_atom in (foreign.output_atom, None):
        reject(lambda: build_annular_terminal_geometry(args.reader, KConfigGen, intent, support, wrong_atom),
               "actual output atom")
    reject(lambda: replace(intent, contours=(intent.contours[0], foreign.contours[1])), "actual inner then outer")
    reject(lambda: replace(intent, direction=1), "forward single blind end")
    script = Path(__file__).with_name("RunAnnularTerminalGeometry121.py")
    source = json.loads(subprocess.check_output(
        [sys.executable, "-I", "-B", str(script), str(args.reader), "observe", str(args.d19)], timeout=45))
    reconstruction = cases["discovery-reconstruction"]
    assert_rims(reconstruction.wire["rims"], source["wire"]["rims"])
    require(all(source["wire"]["kinds"][kind] == count for kind, count in reconstruction.wire["kinds"].items())
            and source["wire"]["body_index"] != reconstruction.wire["body_index"]
            and source["selected_activation"] == [7, 3] and source["attribute_owner_kind_and_definition"],
            "native D19 warm attachment must remain distinct from the generated local topology")
    report = {name: {"bytes": len(case.local_payload), "sha256": digest(case.local_payload), "wire": case.wire}
              for name, case in cases.items()}
    print(json.dumps({"generated": report, "native_discovery": source, "owner_refusals": 8},
                     sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
