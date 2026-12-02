"""Generate a complete bounded ModelHeader from authored history and save context."""

from argparse import ArgumentParser
import json
from math import isfinite
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from WriteModelRevisionRoster import make_roster, open_revision_prefix, require
from WriteSourceCoreHistory import digest, pinned, unique
from CmgrExternal import ExternalFile
from HeaderSelf import HeaderSelf, WriteHeaderSelf
from HeaderTail import HeaderBounds, HeaderTail, KReferenceFlags, WriteHeaderTail

SCHEMA = "kit.research.solidworks.modeled-part-header.v1"
GENERATION = 19000


def bounds(value):
    require(type(value) is list and len(value) == 2, "expected two world bound points")
    for row in value:
        require(
            type(row) is list
            and len(row) == 3
            and all(type(item) in (float, int) and isfinite(item) for item in row),
            "expected three finite metre coordinates",
        )
    low, high = map(tuple, value)
    return HeaderBounds(low, high)


def header_bytes(value):
    keys = {
        "schema",
        "revision",
        "file",
        "created",
        "modified",
        "updated",
        "body_stamp",
        "visible_sketches",
        "bounds_m",
        "license_flag",
        "license_type",
    }
    require(
        type(value) is dict and value.keys() == keys and value["schema"] == SCHEMA,
        "expected a modeled standalone header request",
    )
    file = value["file"]
    require(
        type(file) is dict
        and file.keys() == {"path", "title", "configuration"}
        and all(type(text) is str for text in file.values()),
        "expected the target self file identity",
    )
    created, modified, updated, body_stamp = (
        value[name] for name in ("created", "modified", "updated", "body_stamp")
    )
    require(
        all(
            type(word) is int and 0 <= word <= 0xFFFFFFFF
            for word in (created, modified, updated, body_stamp)
        )
        and created <= updated <= modified,
        "invalid target save clocks or body stamp",
    )
    require(
        type(value["license_flag"]) is int and type(value["license_type"]) is int,
        "expected the target header profile words",
    )
    roster = make_roster(value["revision"])
    writer = open_revision_prefix(roster)
    require(
        roster.features[0].events[0].seconds <= created
        and all(
            event.seconds <= modified for row in roster.features for event in row.events
        ),
        "revision event lies after the target save",
    )
    self_file = ExternalFile(
        file["path"], file["title"], created, 8, file["configuration"]
    )
    tail = HeaderTail(
        body_stamp,
        created,
        updated,
        value["license_flag"],
        value["license_type"],
        KReferenceFlags,
        value["visible_sketches"],
        1,
        bounds(value["bounds_m"]),
    )
    WriteHeaderSelf(writer, GENERATION, HeaderSelf(self_file, modified))
    WriteHeaderTail(writer, GENERATION, tail, Sequential=True)
    return writer.build()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--intent", type=Path, required=True)
    parser.add_argument("--intent-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        request = json.loads(
            pinned(args.intent, args.intent_sha256, 64 * 1024), object_pairs_hook=unique
        )
        data = header_bytes(request)
        with args.out.open("xb") as file:
            file.write(data)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(digest(data))
