from hashlib import sha256 as HashBytes

from convert.Formats.Fusion.ArchiveRead.ArchiveBounds import KArchiveLimit
from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckMatSchema import (
    CheckMatSchema,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckMatValues import (
    CheckMatValues,
    ExactAsset,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    AssetFields,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAssets import (
    ReadSpanAssets,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import (
    ReadSpanProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.SpanAssetView import (
    SpanAssetView,
)


# the legacy alias must carry the same color and reflectance as its bound active appearance
def CheckAliasTone(Actual: SpanAssetView) -> None:
    if Actual.Legacy is None:
        return
    Legacy = AssetFields(Actual.Legacy.Properties)
    Active = AssetFields(Actual.Active.Properties)
    for OldName, NewName in (
        ("generic_diffuse", "opaque_albedo"),
        ("generic_reflectivity_at_0deg", "opaque_f0"),
    ):
        OldField = Legacy.get(OldName)
        NewField = Active.get(NewName)
        if OldField is None or NewField is None or OldField.Connections is not None:
            raise ValueError(
                "Fusion span legacy alias has an unresolved appearance value"
            )
        CheckSpanShape(
            OldField.Value, NewField.Value, "legacy alias color or reflectance"
        )


# independent native controls must witness every extra compatibility asset field
def CheckSpanAlias(Actual: SpanAssetView, Control: SpanAssetView) -> None:
    if Actual.Legacy is None:
        return
    if Control.Legacy is None:
        raise ValueError("Fusion span legacy alias has no independent control witness")
    ExactAsset(Actual.Legacy, Control.Legacy)
    ActualRoots = IndexSchemas(Actual.Package.Schemas)
    ControlRoots = IndexSchemas(Control.Package.Schemas)
    for RoleName in ("GenericSchema", "RenderMaterialSchema"):
        CheckSpanShape(
            ActualRoots[RoleName],
            ControlRoots[RoleName],
            "independently witnessed legacy compatibility schema",
        )


# each distinct save and inherited control must preserve the complete selected material
def CheckSpanAssets(Candidate: bytes, Peers: tuple[bytes, ...]) -> None:
    if len(Peers) != 6 or any(
        type(Value) is not bytes or len(Value) > KArchiveLimit
        for Value in (Candidate, *Peers)
    ):
        raise ValueError(
            "Fusion span material proof requires four saves and two controls"
        )
    Digests = tuple(HashBytes(Value).hexdigest() for Value in (Candidate, *Peers))
    if len(set(Digests)) != len(Digests):
        raise ValueError("Fusion span material proof archives are not unique")
    Initial = ReadSpanAssets(ReadSpanProof(Candidate, Digests[0]))
    if Initial.Legacy is not None or Initial.Intrinsic != Initial.Active:
        raise ValueError(
            "Fusion span preparation must supply a single shared appearance"
        )
    Saves = tuple(
        CheckAssetPeer(Peers[Index], Digests[Index + 1], Initial, True)
        for Index in range(1, 5)
    )
    Before = CheckAssetPeer(Peers[0], Digests[1], Initial, False)
    After = CheckAssetPeer(Peers[5], Digests[6], Initial, False)
    CheckSpanAlias(Before, After)
    CheckSpanAlias(After, Before)
    for Saved in Saves:
        CheckSpanAlias(Saved, Before)
        CheckSpanAlias(Saved, After)


# all peers need complete type checks before any compatibility comparison
def CheckAssetPeer(
    Payload: bytes, Digest: str, Initial: SpanAssetView, NativeSave: bool
) -> SpanAssetView:
    Actual = ReadSpanAssets(ReadSpanProof(Payload, Digest))
    if NativeSave:
        CheckSaveRefs(Actual, Initial)
    CheckMatValues(Actual, Initial)
    CheckMatSchema(Actual.Package, Initial.Package, Actual.Legacy is not None)
    CheckAliasTone(Actual)
    return Actual


# observed save remaps preserve the root physical and visual local reference identities
def CheckSaveRefs(Actual: SpanAssetView, Initial: SpanAssetView) -> None:
    if (
        Actual.PhysicalFields["assetReference"]
        != Initial.PhysicalFields["assetReference"]
        or Actual.VisualFields["assetReference"]
        != Initial.VisualFields["assetReference"]
    ):
        raise ValueError("Fusion span saved body changed a root material reference")
