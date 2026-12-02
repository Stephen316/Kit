"""Generate the bounded ModelHeader revision prefix from authored history."""

from argparse import ArgumentParser
from dataclasses import dataclass
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from WriteSourceCoreHistory import digest, pinned, unique
from HeaderLogs import (
    KHeaderClass,
    KObjectListClass,
    KRevisionList,
    KRevisionStamp,
    KStringArray,
    CheckLogState,
    HeaderLogState,
    RevisionLog,
)
from convert.adapters.solidworks.Container.Archive import EncodeNull, EncodeString
from convert.adapters.solidworks.Container.Definition import ArchiveWriter

SCHEMA = "kit.research.solidworks.modeled-revision-roster.v1"


@dataclass(frozen=True)
class Event:
    actor: str
    seconds: int


@dataclass(frozen=True)
class FeatureHistory:
    tree_id: int
    name: str
    events: tuple[Event, ...]


@dataclass(frozen=True)
class RevisionRoster:
    actors: tuple[str, ...]
    features: tuple[FeatureHistory, ...]
    next_tree_id: int
    session_stamp: int


def require(condition, message):
    if not condition:
        raise ValueError(message)


def make_roster(value):
    keys = {"schema", "actors", "features", "next_tree_id", "session_stamp"}
    require(
        type(value) is dict and value.keys() == keys and value["schema"] == SCHEMA,
        "unsupported authored history request",
    )
    require(
        type(value["actors"]) is list and type(value["features"]) is list,
        "authored history needs ordered lists",
    )
    features = []
    for row in value["features"]:
        require(
            type(row) is dict
            and row.keys() == {"tree_id", "name", "events"}
            and type(row["events"]) is list,
            "invalid authored feature history",
        )
        events = []
        for event in row["events"]:
            require(
                type(event) is dict and event.keys() == {"actor", "seconds"},
                "invalid authored revision event",
            )
            events.append(Event(event["actor"], event["seconds"]))
        features.append(FeatureHistory(row["tree_id"], row["name"], tuple(events)))
    return RevisionRoster(
        tuple(value["actors"]),
        tuple(features),
        value["next_tree_id"],
        value["session_stamp"],
    )


def check_roster(roster):
    actors = roster.actors
    require(
        1 <= len(actors) <= 2
        and all(
            type(actor) is str and actor and not any(c in actor for c in "\0\r\n")
            for actor in actors
        )
        and len(set(actors)) == len(actors),
        "observed distinct one-or-two-user roster",
    )
    require(
        type(roster.next_tree_id) is int
        and type(roster.session_stamp) is int
        and bool(roster.features),
        "history requires generated allocation clocks",
    )
    logs = []
    for feature in roster.features:
        require(
            type(feature.tree_id) is int
            and type(feature.name) is str
            and 1 <= len(feature.events) <= 5,
            "invalid modeled feature log",
        )
        require(
            feature.events[0].actor == actors[0], "creation requires the original user"
        )
        require(
            all(
                type(event.seconds) is int and event.actor in actors
                for event in feature.events
            ),
            "revision event requires an actual roster user",
        )
        require(
            all(
                previous.seconds <= following.seconds
                for previous, following in zip(feature.events, feature.events[1:])
            ),
            "revision clocks must follow event order",
        )
        created, *modified = (event.seconds for event in feature.events)
        logs.append(
            RevisionLog(feature.tree_id, feature.name, created, tuple(modified))
        )
    CheckLogState(
        HeaderLogState(
            actors[0],
            tuple(logs),
            logs[0].CreatedTime,
            roster.next_tree_id,
            roster.session_stamp,
        )
    )
    return {actor: slot for slot, actor in enumerate(actors)}


def write_revision(writer, feature, slots):
    writer.begin_object(KRevisionList, 1)
    writer.u16(len(feature.events))
    for ordinal, event in enumerate(feature.events):
        writer.begin_object(KRevisionStamp, 1)
        writer.u16(int(ordinal > 0))
        writer.u16(slots[event.actor])
        writer.u16(0)
        writer.u32(event.seconds)
        writer.string("Modified" if ordinal else "Created")
    writer.u32(feature.tree_id)
    writer.raw(EncodeString(feature.name))


def open_revision_prefix(roster):
    slots = check_roster(roster)
    writer = ArchiveWriter()
    writer.SetNextIndex(1)
    writer.begin_object(KHeaderClass, 1)
    writer.u32(1)
    writer.begin_object(KStringArray, 0)
    writer.u16(len(roster.actors))
    for actor in roster.actors:
        writer.raw(EncodeString(actor))
    writer.begin_object(KStringArray, 0)
    writer.u16(1)
    writer.string("")
    writer.begin_object(KObjectListClass, 1)
    writer.u16(len(roster.features))
    for feature in roster.features:
        write_revision(writer, feature, slots)
    writer.u32(roster.features[0].events[0].seconds)
    writer.u32(roster.next_tree_id)
    writer.raw(EncodeNull())
    writer.u32(roster.session_stamp)
    return writer


def build_revision_prefix(roster):
    return open_revision_prefix(roster).build()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--intent", type=Path, required=True)
    parser.add_argument("--intent-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        roster = make_roster(
            json.loads(
                pinned(args.intent, args.intent_sha256, 64 * 1024),
                object_pairs_hook=unique,
            )
        )
        result = build_revision_prefix(roster)
        with args.out.open("xb") as file:
            file.write(result)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(digest(result))
