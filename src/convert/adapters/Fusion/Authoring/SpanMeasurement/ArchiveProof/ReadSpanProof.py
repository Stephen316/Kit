from hashlib import sha256 as HashBytes

from convert.Formats.Fusion.ArchiveRead.ArchiveBounds import KArchiveLimit
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument


# proof archives must stay bound to the exact immutable bytes supplied by the receipt
def ReadSpanProof(Payload: bytes, Digest: str) -> DocumentModel:
    if type(Payload) is not bytes or len(Payload) > KArchiveLimit:
        raise ValueError("Fusion span proof requires bounded immutable archive bytes")
    if HashBytes(Payload).hexdigest() != Digest:
        raise ValueError("Fusion span proof archive digest differs")
    Native = ReadDocument(Payload)
    if (
        len(Native.Bodies) != 1
        or len(Native.Snapshots) != 1
        or len(Native.Materials) != 1
        or Native.Meshes
        or Native.Forms
        or Native.Images
        or Native.Properties is not None
        or Native.Redirects is not None
    ):
        raise ValueError(
            "Fusion span proof archive has unsupported document components"
        )
    return Native
