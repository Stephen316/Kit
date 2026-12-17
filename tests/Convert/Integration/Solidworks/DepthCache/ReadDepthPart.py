from hashlib import sha256 as ShaTwoFiveSix
from struct import pack_into as PackInto

from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Resolved.RectanglePart import (
    RectanglePart,
    ReadRectPart,
)
from tests.Convert.Api.ApiTestPaths import KRootPath

# the native archive preserves the cancellation case independently of generated geometry
KDepthSource = (
    KRootPath / "re/automation/Acceptance/DepthCache/Inputs/OffsetCancellation.SLDPRT"
)


# complete archive traversal makes corrupt cache refusals observable at the feature boundary
def ReadDepthPart(Patches: tuple[tuple[int, float], ...] = ()) -> RectanglePart:
    Source = KDepthSource.read_bytes()
    assert ShaTwoFiveSix(Source).hexdigest() == (
        "a4f45fe99d0352cd046550db97b2156a92579f5eedb8accb01b123fd77a4e38b"
    )
    Streams = SldprtArchive.from_bytes(Source).streams
    Resolved = bytearray(Streams["Contents/Config-0-ResolvedFeatures"])
    for Offset, Value in Patches:
        PackInto("<d", Resolved, Offset, Value)
    return ReadRectPart(
        Streams["Contents/Config-0"],
        bytes(Resolved),
        19000,
        HeaderData=Streams["Contents/Config-0-ModelHeader"],
    )
