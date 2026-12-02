"""Project a source summary clock and construct a fresh core properties member."""

from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(ROOT / "src"), str(HERE.parent), str(HERE)]

from CmgrIndex import KConfigurationIndex, ReadCmgrIndex
from PartDocProperties import (
    CoreProperties,
    CustomSummary,
    EPOCH,
    EncodeDocumentProperties,
    ReadCoreProperties,
    SummaryTime,
)
from PartOpc import CORE_PROPERTIES
from ReadSavedRevisionActors import ReadModelSaveHistory
from convert.adapters.solidworks.Container.Archive import ContainerMo
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Properties.ReadSummarySave import ReadSummarySave

SCHEMA = "kit.research.solidworks.source-core-history.v1"
MODEL_HEADER = "Contents/Config-0-ModelHeader"


def digest(value):
    return sha256(value).hexdigest()


def pinned(path, expected, limit):
    with path.open("rb") as handle:
        value = handle.read(limit + 1)
    if len(value) > limit or digest(value) != expected:
        raise ValueError(f"input size or SHA-256 differs: {path.name}")
    return value


def unique(items):
    value = dict(items)
    if len(value) != len(items):
        raise ValueError("duplicate source evidence member")
    return value


def utc_seconds(text):
    if not isinstance(text, str) or not text.endswith("Z"):
        raise ValueError("core property requires canonical UTC time")
    value = datetime.fromisoformat(text)
    offset = int((value - EPOCH).total_seconds())
    if SummaryTime(offset).isoformat(timespec="seconds").replace("+00:00", "Z") != text:
        raise ValueError("core property requires a representable whole UTC second")
    return offset


def project(data):
    source = SldprtArchive.from_bytes(data)
    generation = ContainerMo(source.streams)
    header = source.require(MODEL_HEADER)
    core = source.require(CORE_PROPERTIES)
    configuration = source.require(KConfigurationIndex)
    if header != source.require("Header2"):
        raise ValueError("ModelHeader copies disagree")
    values = ReadSummarySave(core)
    if values is None:
        raise ValueError("source core properties contain an unqualified field")
    history = ReadModelSaveHistory(header, generation)
    observed = ReadCoreProperties(generation, core)
    history.ModifierSlot(values["last_modified_by"])
    if observed != CoreProperties(
        values["last_modified_by"], history.Creation, history.Modified
    ):
        raise ValueError("source core provenance disagrees with the typed ModelHeader")
    index = ReadCmgrIndex(configuration, generation)
    if (
        index.LastSavedTime != observed.ModifiedTime
        or index.SessionStamp != history.SessionStamp
    ):
        raise ValueError("configuration index and ModelHeader save state disagree")
    if (utc_seconds(values["created_utc"]), utc_seconds(values["modified_utc"])) != (
        observed.CreatedTime,
        observed.ModifiedTime,
    ) or observed.CreatedTime > observed.ModifiedTime:
        raise ValueError("source core chronology disagrees")
    return {
        "schema": SCHEMA,
        "generation": generation,
        "source_sha256": digest(data),
        "model_header_sha256": digest(header),
        "core_properties_sha256": digest(core),
        "configuration_index_sha256": digest(configuration),
        "source_save": values,
    }


def generate(evidence, modifier, modified):
    if (
        not isinstance(evidence, dict)
        or set(evidence)
        != {
            "schema",
            "generation",
            "source_sha256",
            "model_header_sha256",
            "core_properties_sha256",
            "configuration_index_sha256",
            "source_save",
        }
        or evidence["schema"] != SCHEMA
    ):
        raise ValueError("invalid source core history evidence")
    for key in (
        "source_sha256",
        "model_header_sha256",
        "core_properties_sha256",
        "configuration_index_sha256",
    ):
        value = evidence[key]
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(c not in "0123456789abcdef" for c in value)
        ):
            raise ValueError("source core evidence requires physical custody pins")
    values = evidence["source_save"]
    if not isinstance(values, dict) or set(values) != {
        "last_modified_by",
        "created_utc",
        "modified_utc",
    }:
        raise ValueError("invalid source save fields")
    if (
        not isinstance(values["last_modified_by"], str)
        or not values["last_modified_by"]
    ):
        raise ValueError("source save needs its observed modifier")
    created = utc_seconds(values["created_utc"])
    previous = utc_seconds(values["modified_utc"])
    target = utc_seconds(modified)
    if not created <= previous <= target:
        raise ValueError("target save time precedes the retained source save history")
    state = CoreProperties(modifier, created, target)
    generation = evidence["generation"]
    result = EncodeDocumentProperties(generation, state, CustomSummary(False, 0))[
        CORE_PROPERTIES
    ]
    if ReadCoreProperties(generation, result) != state:
        raise ValueError("generated core properties do not read back")
    return result


def main():
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    project_args = actions.add_parser("project")
    project_args.add_argument("--source", type=Path, required=True)
    project_args.add_argument("--source-sha256", required=True)
    make_args = actions.add_parser("generate")
    make_args.add_argument("--evidence", type=Path, required=True)
    make_args.add_argument("--evidence-sha256", required=True)
    make_args.add_argument("--modified-by", required=True)
    make_args.add_argument("--modified-utc", required=True)
    for action in (project_args, make_args):
        action.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    try:
        if options.action == "project":
            data = pinned(options.source, options.source_sha256, 64 * 1024 * 1024)
            result = (
                json.dumps(project(data), sort_keys=True, indent=2, allow_nan=False)
                + "\n"
            ).encode()
        else:
            evidence = json.loads(
                pinned(options.evidence, options.evidence_sha256, 32768),
                object_pairs_hook=unique,
            )
            result = generate(evidence, options.modified_by, options.modified_utc)
        with options.output.open("xb") as handle:
            handle.write(result)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(digest(result))


if __name__ == "__main__":
    main()
