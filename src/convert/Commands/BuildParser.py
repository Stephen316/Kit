from argparse import ArgumentParser
from pathlib import Path as FilePath

from convert.Commands.ConvertArgs import AddConvertMut
from convert.Commands.DecodeArgs import AddDecodeMut
from convert.Commands.ResearchArgs import AddResearchMut


# command discovery and validation need one consistent public argument contract
def BuildParser(VersionText: str | None = None) -> ArgumentParser:
    if VersionText is None:
        from importlib.metadata import version as GetVersion

        VersionText = GetVersion("unicad-kit")
    Parser = ArgumentParser(
        prog="kit",
        description="Convert CAD files and inspect decoded data.",
        allow_abbrev=False,
    )
    _ = Parser.add_argument(
        "--version",
        action="version",
        version=VersionText,
    )
    Commands = Parser.add_subparsers(dest="Command", required=True)
    Formats = Commands.add_parser(
        "formats",
        help="List registered readers and writers",
        description="List registry metadata, not qualified feature or conversion support.",
        allow_abbrev=False,
    )
    _ = Formats.add_argument(
        "FormatName",
        nargs="?",
        metavar="FORMAT",
        help="Select a registered format identifier or alias",
    )
    _ = Formats.add_argument(
        "--json",
        dest="JsonOutput",
        action="store_true",
        help="Print machine-readable JSON",
    )
    Convert = Commands.add_parser(
        "convert", help="Convert an input file to an output format", allow_abbrev=False
    )
    AddConvertMut(Convert)
    Decode = Commands.add_parser(
        "decode", help="Inspect decoded data for development", allow_abbrev=False
    )
    _ = Decode.add_argument("Source", type=FilePath, metavar="SOURCE")
    AddDecodeMut(Decode)
    Candidate = Commands.add_parser(
        "prepare-fusion",
        help="Prepare an unqualified Fusion circular span candidate for measurement",
        allow_abbrev=False,
    )
    _ = Candidate.add_argument("Source", type=FilePath, metavar="SOURCE.json")
    _ = Candidate.add_argument("Destination", type=FilePath, metavar="DESTINATION.f3d")
    _ = Candidate.add_argument(
        "--finish-mode",
        dest="FinishMode",
        choices=("shared", "direct-modern-v1"),
        default="shared",
        help="Select the generated Fusion appearance relationship",
    )
    Published = Commands.add_parser(
        "publish-fusion",
        help="Publish an exact qualified Fusion circular span candidate",
        allow_abbrev=False,
    )
    _ = Published.add_argument("Source", type=FilePath, metavar="SOURCE.json")
    _ = Published.add_argument("CandidatePath", type=FilePath, metavar="CANDIDATE.f3d")
    _ = Published.add_argument("ReceiptPath", type=FilePath, metavar="RECEIPT.json")
    _ = Published.add_argument("Destination", type=FilePath, metavar="DESTINATION.f3d")
    _ = Published.add_argument(
        "--evidence",
        dest="EvidencePath",
        type=FilePath,
        required=True,
        metavar="DIRECTORY",
    )
    Research = Commands.add_parser(
        "research",
        help="Run PR94 deterministic research tools from a trusted checkout",
        allow_abbrev=False,
    )
    AddResearchMut(Research)
    RunParser = Commands.add_parser(
        "run",
        help="Run CAD file or catalogue research from a trusted checkout",
        allow_abbrev=False,
    )
    AddResearchMut(RunParser, ("fusion", "solidworks", "auto"))
    return Parser
