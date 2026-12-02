from typing import TYPE_CHECKING

from convert.adapters.solidworks.Core.Adapter import (
    SldprtAdapter as SldprtAdapter,
    read_sldprt as ReadSldprt,
)
from convert.adapters.solidworks.Assembly.Assembly import (
    NativeAssembly as NativeAsm,
    NativeAssemblyConfiguration as NativeAsmConfig,
    NativeAssemblyDefinition as NativeAsmDefinition,
    NativeAssemblyFile as NativeAsmFile,
    NativeAssemblyOccurrence as NativeAsmItem,
    NativeDisplayComponent as NativeDisplayComponent,
    NativeDisplayState as NativeDisplayState,
    NativeMate as NativeMate,
    NativeMateEntity as NativeMateEntity,
    NativeMateList as NativeMateList,
    NativeOccurrencePath as NativeItemPath,
    NativeTessellationFace as NativeTessellationFace,
    decode_display_lists as DecodeDisplayLists,
    decode_mate_list as DecodeMateList,
    decode_native_assembly as DecodeNativeAsm,
    decode_tessellation_faces as DecodeTessellationFaces,
    expand_occurrence_paths as ExpandItemPaths,
)
from convert.adapters.solidworks.Container.Container import (
    SldprtArchive as SldprtArchive,
    SldprtFormatError as SldprtFormatError,
    StreamRecord as StreamRecord,
    build_sldprt as BuildSldprt,
)
from convert.adapters.solidworks.Core.Display import neutral_meshes as NeutralMeshes
from convert.adapters.solidworks.Core.Records.NativeClass import (
    NativeClass as NativeClass,
)
from convert.adapters.solidworks.Core.Records.NativeName import NativeName as NativeName
from convert.adapters.solidworks.Core.Native import (
    NativeConfiguration as NativeConfig,
    NativeConstraint as NativeRule,
    NativeDimension as NativeDimension,
    NativeEndSpec as NativeEndSpec,
    NativeFeature as NativeFeature,
    NativeMarker as NativeMarker,
    NativeModel as NativeModel,
    NativeOperand as NativeOperand,
    NativeOperation as NativeOperation,
    NativePlane as NativePlane,
    NativeProfile as NativeProfile,
    NativeScalar as NativeScalar,
    NativeSketch as NativeSketch,
    decode_native_model as DecodeNativeModel,
)
from convert.adapters.solidworks.Container.Parasolid import (
    ParasolidPayload as ParasolidPayload,
    ParasolidWriteError as ParasolidWriteError,
    contains_parasolid_payload as ContainsParasolidPayload,
    decode_brep_model as DecodeBrepModel,
    decode_partition_stream as DecodePartitionStream,
    encode_blank_partition_stream as EncodeBlankPartition,
    encode_brep_model as EncodeBrepModel,
    encode_partition_stream as EncodePartitionStream,
    is_native_parasolid_payload as IsNativeParasolidPayload,
)

if TYPE_CHECKING:
    from convert.adapters.solidworks import Archive as Archive
    from convert.adapters.solidworks import Assembly as Assembly
    from convert.adapters.solidworks import Config as Config
    from convert.adapters.solidworks import Container as Container
    from convert.adapters.solidworks import Core
    from convert.adapters.solidworks import Resolved as Resolved
    from convert.adapters.solidworks import Sketch as Sketch
    from convert.adapters.solidworks.Core.Writing.SavedPart.ReencodeSavedPart import (
        ReencodeSavedPart as ReencodeSavedPart,
    )

# public discovery must retain the saved codec without importing native authoring eagerly
KAllValue = [
    NameValue
    for NameValue in globals()
    if not NameValue.startswith("_") and NameValue != "TYPE_CHECKING"
] + ["ReencodeSavedPart"]

# this binding exists because shared behavior needs one stable value
NativeAssembly = NativeAsm

# this binding exists because shared behavior needs one stable value
NativeAssemblyConfiguration = NativeAsmConfig

# this binding exists because shared behavior needs one stable value
NativeAssemblyDefinition = NativeAsmDefinition

# this binding exists because shared behavior needs one stable value
NativeAssemblyFile = NativeAsmFile

# this binding exists because shared behavior needs one stable value
NativeAssemblyOccurrence = NativeAsmItem

# this binding exists because shared behavior needs one stable value
NativeConfiguration = NativeConfig

# this binding exists because shared behavior needs one stable value
NativeConstraint = NativeRule

# this binding exists because shared behavior needs one stable value
NativeOccurrencePath = NativeItemPath

# this binding exists because shared behavior needs one stable value
build_sldprt = BuildSldprt

# this binding exists because shared behavior needs one stable value
contains_parasolid_payload = ContainsParasolidPayload

# this binding exists because shared behavior needs one stable value
decode_brep_model = DecodeBrepModel

# this binding exists because shared behavior needs one stable value
decode_display_lists = DecodeDisplayLists

# this binding exists because shared behavior needs one stable value
decode_mate_list = DecodeMateList

# this binding exists because shared behavior needs one stable value
decode_native_assembly = DecodeNativeAsm

# this binding exists because shared behavior needs one stable value
decode_native_model = DecodeNativeModel

# this binding exists because shared behavior needs one stable value
decode_partition_stream = DecodePartitionStream

# this binding exists because shared behavior needs one stable value
decode_tessellation_faces = DecodeTessellationFaces

# this binding exists because shared behavior needs one stable value
encode_blank_partition_stream = EncodeBlankPartition

# this binding exists because shared behavior needs one stable value
encode_brep_model = EncodeBrepModel

# this binding exists because shared behavior needs one stable value
encode_partition_stream = EncodePartitionStream

# this binding exists because shared behavior needs one stable value
expand_occurrence_paths = ExpandItemPaths

# this binding exists because shared behavior needs one stable value
is_native_parasolid_payload = IsNativeParasolidPayload

# this binding exists because shared behavior needs one stable value
neutral_meshes = NeutralMeshes

# this binding exists because shared behavior needs one stable value
read_sldprt = ReadSldprt

# wildcard compatibility must retain existing public names while resolving the saved codec lazily
__all__ = [
    "Archive",
    "Assembly",
    "Config",
    "Container",
    "Core",
    "Resolved",
    "Sketch",
    "SldprtAdapter",
    "ReadSldprt",
    "NativeAsm",
    "NativeAsmConfig",
    "NativeAsmDefinition",
    "NativeAsmFile",
    "NativeAsmItem",
    "NativeDisplayComponent",
    "NativeDisplayState",
    "NativeMate",
    "NativeMateEntity",
    "NativeMateList",
    "NativeItemPath",
    "NativeTessellationFace",
    "DecodeDisplayLists",
    "DecodeMateList",
    "DecodeNativeAsm",
    "DecodeTessellationFaces",
    "ExpandItemPaths",
    "SldprtArchive",
    "SldprtFormatError",
    "StreamRecord",
    "BuildSldprt",
    "NeutralMeshes",
    "ReencodeSavedPart",
    "NativeClass",
    "NativeName",
    "NativeConfig",
    "NativeRule",
    "NativeDimension",
    "NativeEndSpec",
    "NativeFeature",
    "NativeMarker",
    "NativeModel",
    "NativeOperand",
    "NativeOperation",
    "NativePlane",
    "NativeProfile",
    "NativeScalar",
    "NativeSketch",
    "DecodeNativeModel",
    "ParasolidPayload",
    "ParasolidWriteError",
    "ContainsParasolidPayload",
    "DecodeBrepModel",
    "DecodePartitionStream",
    "EncodeBlankPartition",
    "EncodeBrepModel",
    "EncodePartitionStream",
    "IsNativeParasolidPayload",
    "KAllValue",
    "NativeAssembly",
    "NativeAssemblyConfiguration",
    "NativeAssemblyDefinition",
    "NativeAssemblyFile",
    "NativeAssemblyOccurrence",
    "NativeConfiguration",
    "NativeConstraint",
    "NativeOccurrencePath",
    "build_sldprt",
    "contains_parasolid_payload",
    "decode_brep_model",
    "decode_display_lists",
    "decode_mate_list",
    "decode_native_assembly",
    "decode_native_model",
    "decode_partition_stream",
    "decode_tessellation_faces",
    "encode_blank_partition_stream",
    "encode_brep_model",
    "encode_partition_stream",
    "expand_occurrence_paths",
    "is_native_parasolid_payload",
    "neutral_meshes",
    "read_sldprt",
]

# the public saved codec stays deferred so ordinary readers do not load native authoring
KPublicExports = {
    "ReencodeSavedPart": (
        "convert.adapters.solidworks.Core.Writing.SavedPart.ReencodeSavedPart",
        "ReencodeSavedPart",
    ),
}


# attribute fallback preserves the saved codec entry point without eager authoring imports
def __getattr__(NameText: str) -> object:
    from convert.LazyExport import LoadExportMut

    return LoadExportMut(__name__, globals(), KPublicExports, NameText)


# interactive discovery must include the saved codec before a caller first resolves it
def __dir__() -> list[str]:
    from convert.LazyExport import ListExports

    return ListExports(globals(), KPublicExports)
