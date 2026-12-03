from hashlib import sha256 as HashBytes
from json import dumps as DumpJson
from pathlib import Path as FilePath
from typing import cast as CastValue

from convert.adapters.Fusion.Authoring.StageSpanBytes import StageSpanBytes
from convert.adapters.Fusion.Native.FixedPrism.CheckFixedSnap import CheckFixedSnap
from convert.adapters.Fusion.Native.FixedPrism.ReadFixedRect import ReadFixedRect
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphValues import NumberValue
from convert.adapters.Fusion.Native.Graph.ReadExtentMode import ReadExtentMode
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.adapters.Fusion.Native.Projection.ProjectPrism import ProjectPrism
from convert.adapters.Fusion.State.EncodeState import EncodeState
from convert.adapters.Staging.PathStaging import HasPath
from convert.Formats.Fusion.ArchiveRead.ArchiveBounds import KArchiveLimit
from convert.Formats.Fusion.BrepCodec.Prism.Models.PrismHistory import PrismHistory
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from interchange.Records.RecordSource import CadSource


# a fixed saved cuboid can only be reserialized from its complete unchanged native model
def ReencodeCuboid(Source: FilePath, Target: FilePath) -> str:
    InputPath = Source.expanduser().absolute()
    Destination = Target.expanduser().absolute()
    if InputPath.suffix.casefold() != ".f3d" or Destination.suffix.casefold() != ".f3d":
        raise ValueError("Fixed cuboid roundtrip requires .f3d paths")
    if HasPath(Destination):
        raise FileExistsError(Destination)
    with InputPath.open("rb") as Stream:
        Payload = Stream.read(KArchiveLimit + 1)
    if len(Payload) > KArchiveLimit:
        raise ValueError("Fusion ZIP exceeds input size limit")
    Model = ReadDocument(Payload)
    CheckCuboid(Model, HashBytes(Payload).hexdigest())
    State = EncodeState(Model)
    if not isinstance(State, dict):
        raise ValueError("Native cuboid reserialization requires typed document state")
    Fields = CastValue(dict[str, object], State).get("fields")
    if not isinstance(Fields, dict):
        raise ValueError("Native cuboid reserialization requires typed document fields")
    CheckWireBytes(
        {
            NameValue: Value
            for NameValue, Value in CastValue(dict[str, object], Fields).items()
            if NameValue != "Previews"
        }
    )
    Candidate = EmitParsed(Model)
    Reread = ReadDocument(Candidate)
    if DumpJson(State, sort_keys=True, allow_nan=False) != DumpJson(
        EncodeState(Reread), sort_keys=True, allow_nan=False
    ):
        raise ValueError("Native cuboid reserialization changes typed source state")
    StageSpanBytes(Candidate, Destination)
    return HashBytes(Candidate).hexdigest()


# the strict native projector verifies all fixed sketch and extrusion owners together
def CheckCuboid(Model: DocumentModel, Digest: str) -> None:
    if (
        len(Model.Bodies) != 1
        or not isinstance(Model.Bodies[0].History, PrismHistory)
        or len(Model.Materials) != 1
        or Model.Materials[0].Package.Resources is not None
        or Model.Images
        or Model.Forms
        or Model.Meshes
        or Model.Redirects is not None
    ):
        raise ValueError("Native roundtrip requires a single fixed XY cuboid")
    Graph = BuildGraph(Model)
    Context = SelectExtrusion(Graph)
    if (
        ReadExtentMode(Context.Extrude) != "one_sided"
        or NumberValue(Context.Along.Fields["value"]) <= 0.0
        or NumberValue(Context.Taper.Fields["value"]) != 0.0
        or Graph.ByClass("VMBrepRef")
    ):
        raise ValueError(
            "Native roundtrip requires a positive untapered fixed XY cuboid"
        )
    _ = ReadFixedRect(Graph, Context)
    CheckFixedSnap(Graph, Context, Model)
    _ = ProjectPrism(Model, CadSource("fusion.f3d", "", Digest), Graph)


# source image resources are checked separately and raw bytes cannot populate model fields
def CheckWireBytes(State: object) -> None:
    if isinstance(State, dict):
        Members = CastValue(dict[str, object], State)
        if Members.keys() == {"bytes"} and Members["bytes"] != "":
            raise ValueError(
                "Fixed cuboid wire state contains unidentified payload bytes"
            )
        for Value in Members.values():
            CheckWireBytes(Value)
    elif isinstance(State, list):
        for Value in CastValue(list[object], State):
            CheckWireBytes(Value)
