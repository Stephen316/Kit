"""Compare Origin's numeric trailer with independently bound profile fields."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "re/solidworks/WriterResearch")]

from OrdinaryResolved import ReadResolvedSystem
from VerifyConfigRoot import CAPTURE_REVISION, principal_captures, require
from convert.adapters.solidworks.Config.OrdinaryMap import ReadOrdinaryMap
from convert.adapters.solidworks.Container.Archive import ContainerMo
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Resolved.ContourChain import ReadChainState
from convert.adapters.solidworks.Resolved.ContourTrim import ReadRectTrim
from convert.adapters.solidworks.Resolved.OriginProfile import ReadOrigin
from convert.adapters.solidworks.Resolved.ProfilePlane import ReadProfileRef
from convert.adapters.solidworks.Resolved.ProfileSketch import ReadProfileBody
from convert.adapters.solidworks.Resolved.ResolvedHead import OpenResolved
from convert.adapters.solidworks.Resolved.SystemPrefix import ReadSysPrefix

STREAM = "Contents/Config-0-ResolvedFeatures"


def trace(blob):
    archive = SldprtArchive.from_bytes(blob)
    generation = ContainerMo(archive.streams)
    config, model = ReadOrdinaryMap(archive.require("Contents/Config-0"), generation)
    stream = archive.require(STREAM)
    cursor = OpenResolved(stream, config, 18 + model["atom_count"])
    typed_cursor = OpenResolved(stream, config, 18 + model["atom_count"])
    ReadSysPrefix(typed_cursor)
    origin = ReadOrigin(typed_cursor, generation)
    system = ReadResolvedSystem(cursor, generation)
    require(cursor.Offset == typed_cursor.Offset, "matching Origin return boundaries")
    require(
        (typed_cursor.NextIndex, typed_cursor.Classes, typed_cursor.Objects)
        == (cursor.NextIndex, cursor.Classes, cursor.Objects),
        "matching Origin allocation maps",
    )
    require(
        (origin.StateValue,) == unpack_from("<I", stream, origin.StateOffset)
        and origin.StateValue == system.Origin.ProfileState,
        "same numeric Origin owner and wire bytes",
    )
    authored = ReadProfileBody(cursor, generation)
    edges = tuple(
        edge["native_id"]
        for edge in authored.Geometry["lines"]
        if edge["native_id"] >= 0
    )
    has_atom = bool(model["atom_count"])
    ReadChainState(cursor, has_atom, edges)
    ReadProfileRef(cursor, generation)
    owner = {
        "profile_object": authored.ObjectIndex,
        "native_feature_id": authored.FeatureId,
    }
    trim = ReadRectTrim(cursor, owner, edges, int(has_atom))
    return {
        "input_sha256": sha256(blob).hexdigest(),
        "origin_state_span": [origin.StateOffset, 4],
        "origin_state": origin.StateValue,
        "origin_feature_update_stamp": system.Origin.Feature.UpdateStamp,
        "origin_regen_time": system.Origin.Feature.RegenTime,
        "origin_support_time": origin.Support.TimeValue,
        "authored_derived_stamp": trim["state_word"],
        "stamp_difference": trim["state_word"] - origin.StateValue,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--candidate-sha256", required=True)
    args = parser.parse_args()
    candidate = args.candidate.read_bytes()
    require(sha256(candidate).hexdigest() == args.candidate_sha256, "candidate SHA-256")
    controls = []
    for _, asset, blob, _, observation in principal_captures():
        controls.append(
            {
                "file": Path(asset["path"]).name,
                "body_count": observation["body_count"],
                "volume_mm3": observation["volume_mm3"],
                **trace(blob),
            }
        )
    print(
        json.dumps(
            {
                "capture_revision": CAPTURE_REVISION,
                "stream": STREAM,
                "controls": controls,
                "candidate": trace(candidate),
                "origin_runtime_meaning": "unresolved",
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
