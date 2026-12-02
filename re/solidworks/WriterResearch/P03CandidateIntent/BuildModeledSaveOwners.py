"""Build the bounded save-clock members together from one explicit target state."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from WriteModeledPartHeader import GENERATION, header_bytes, require
from WriteSourceCoreHistory import CORE_PROPERTIES, MODEL_HEADER, digest, pinned, unique
from CmgrIndex import CmgrIndex, EncodeCmgrIndex, KConfigurationIndex
from PartDocProperties import CoreProperties, CustomSummary, EncodeDocumentProperties
from PartFraming import EncodeRecordTime

SCHEMA = "kit.research.solidworks.modeled-save-owners.v1"


def build_save_owners(request):
    require(
        type(request) is dict
        and request.keys()
        == {"schema", "header", "modifier", "configuration_geometry_stamp"}
        and request["schema"] == SCHEMA,
        "expected modeled standalone save owner request",
    )
    header = request["header"]
    generated_header = header_bytes(header)
    modifier = request["modifier"]
    revision = header["revision"]
    require(
        type(modifier) is str and modifier in revision["actors"],
        "target modifier must belong to the modeled revision roster",
    )
    index = EncodeCmgrIndex(
        GENERATION,
        CmgrIndex(
            0,
            header["file"]["configuration"],
            revision["session_stamp"],
            request["configuration_geometry_stamp"],
            header["modified"],
        ),
    )
    core = EncodeDocumentProperties(
        GENERATION,
        CoreProperties(modifier, header["created"], header["modified"]),
        CustomSummary(False, 0),
    )[CORE_PROPERTIES]
    return {
        MODEL_HEADER: generated_header,
        "Header2": generated_header,
        KConfigurationIndex: index,
        CORE_PROPERTIES: core,
    }, EncodeRecordTime(header["modified"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--intent", type=Path, required=True)
    parser.add_argument("--intent-sha256", required=True)
    parser.add_argument("--out-directory", type=Path, required=True)
    args = parser.parse_args()
    try:
        request = json.loads(
            pinned(args.intent, args.intent_sha256, 64 * 1024), object_pairs_hook=unique
        )
        members, clock = build_save_owners(request)
        sidecars = {
            "schema": SCHEMA,
            "dos_utc_clock": clock,
            "members": {path: digest(data) for path, data in members.items()},
            "part_archive_generated": False,
        }
        receipt = (json.dumps(sidecars, sort_keys=True, indent=2) + "\n").encode()
        args.out_directory.mkdir()
        for path, data in members.items():
            member = args.out_directory / path
            member.parent.mkdir(parents=True, exist_ok=True)
            with member.open("xb") as file:
                file.write(data)
        with (args.out_directory / "GeneratedSaveOwners.json").open("xb") as file:
            file.write(receipt)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(digest(receipt))
