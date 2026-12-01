from hashlib import sha256 as HashBytes
from struct import error as StructError

from convert.adapters.solidworks.Core.Native import NativeModel
from interchange.document.Models.DocumentModel import CadDocument


# retained bytes and a unique selected configuration keep the reference tied to its archive
def ReadSupport(Document: CadDocument) -> NativeModel | None:
    from convert.adapters.solidworks.Container.Container import (
        SldprtArchive,
        SldprtFormatError,
    )
    from convert.adapters.solidworks.Container.Format import (
        KComponentTreeStream,
        KitDocStream,
    )
    from convert.adapters.solidworks.Core.Adapter import (
        Configurations,
        KSourceBytesKey,
        KSourceFormatKey,
        KSourceShaTwoFiveSixKey,
        NativePartModel,
    )

    Payload = Document.metadata.get(KSourceBytesKey)
    Digest = Document.source.sha256
    if (
        Document.source.format_id != "solidworks.sldprt"
        or Document.metadata.get(KSourceFormatKey) != Document.source.format_id
        or Document.assembly is not None
        or len(Document.configurations) != 1
        or not Document.configurations[0].active
        or not isinstance(Payload, bytes)
        or HashBytes(Payload).hexdigest() != Digest
        or Document.metadata.get(KSourceShaTwoFiveSixKey) != Digest
    ):
        return None
    try:
        Archive = SldprtArchive.from_bytes(Payload)
        if str(Archive.format_version) != Document.source.container_version or (
            Archive.get(KitDocStream) is not None
            or Archive.get(KComponentTreeStream) is not None
        ):
            return None
        Model = NativePartModel(Archive, None)
    except (SldprtFormatError, StructError):
        return None
    if (
        not Model.configurations
        or Configurations(Model, None) != Document.configurations
    ):
        return None
    return Model
