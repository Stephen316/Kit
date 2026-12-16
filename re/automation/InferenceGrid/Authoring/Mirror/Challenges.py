# SPDX-License-Identifier: MIT
from hashlib import sha256
import struct

from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Container.Container import BuildSldprt
from InferenceGrid.Authoring.OperationFields import Require
from InferenceGrid.Authoring.Mirror.Decode import Decode


def Challenges(raw):
    decoded = Decode(raw)
    ownership = decoded["ownership"]
    name = "Contents/Config-0-ResolvedFeatures"
    streams = SldprtArchive.from_bytes(raw).streams
    data = streams[name]
    trials = {
        "merge": (ownership["source_reference"]["end"], struct.pack("<i", 1)),
        "knit": (ownership["helper"]["end"], b"\x01"),
        "wrong_datum": (ownership["plane_component"]["end"] - 14, struct.pack("<i", 3)),
        "unknown_schema": (ownership["mirror"]["offset"] + 2, struct.pack("<H", 2)),
    }
    result = []
    for key, (offset, value) in trials.items():
        changed = data[:offset] + value + data[offset + len(value) :]
        Require(changed != data, "mutation did not change source")
        candidate = BuildSldprt({**streams, name: changed}, Template=raw)
        try:
            Decode(candidate)
        except (ValueError, TypeError, KeyError) as error:
            result.append(
                dict(
                    challenge=key,
                    source=sha256(candidate).hexdigest(),
                    status="refused",
                    reason=str(error),
                )
            )
        else:
            raise ValueError("mirror accepted invalid source: " + key)
    renamed = {}
    replacements = (
        ("RecipeFeature", "RenameFeature"),
        ("SeedFeature", "OtherOwnerX"),
        ("Right Plane", "Other Plane"),
        ("SeedBody", "OtherSrc"),
        ("MirrorBody", "OtherBodyX"),
    )
    for key, value in streams.items():
        for before, after in replacements:
            Require(len(before) == len(after), "rename length differs")
            value = value.replace(before.encode("utf-16le"), after.encode("utf-16le"))
            value = value.replace(before.encode("ascii"), after.encode("ascii"))
        renamed[key] = value
    candidate = BuildSldprt(renamed, Template=raw)
    changed = Decode(candidate)
    Require(
        changed["source_owner_name"] == "OtherOwnerX"
        and changed["plane_owner_name"] == "Other Plane"
        and changed["pattern_body_names"] == ["OtherSrc"]
        and changed["output_body_name"] == "OtherBodyX"
        and changed["transform_array"] == decoded["transform_array"],
        "mirror depends on display names",
    )
    result.append(
        dict(
            challenge="renamed_owners",
            source=sha256(candidate).hexdigest(),
            status="matched",
        )
    )
    candidate = BuildSldprt(
        {**streams, name: data[: ownership["mirror"]["end"] - 1]}, Template=raw
    )
    try:
        Decode(candidate)
    except (ValueError, TypeError, KeyError) as error:
        result.append(
            dict(
                challenge="truncated_record",
                source=sha256(candidate).hexdigest(),
                status="refused",
                reason=str(error),
            )
        )
    else:
        raise ValueError("mirror accepted truncated record")
    return result
