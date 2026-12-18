from hashlib import sha256 as ShaDigest
from json import dumps as EncodeJson, loads as DecodeJson
from pathlib import Path as FilePath
from typing import cast as CastValue


# compact link accounting must bind the complete component document and preserve unresolved evidence
def CheckLinkHash(TargetPath: FilePath) -> None:
    Receipt = DecodeJson((TargetPath / "receipt.json").read_bytes())
    Document = DecodeJson((TargetPath / "document.json").read_bytes())
    assert Receipt["counts_scope"] == "root_without_linked_documents"
    for Linked in Receipt["linked_sources"]:
        Current: object = Document
        for Segment in Linked["path"].split("/")[1:]:
            Current = (
                CastValue(list[object], Current)[int(Segment)]
                if isinstance(Current, list)
                else CastValue(dict[str, object], Current)[Segment]
            )
        Payload = EncodeJson(
            Current, separators=(",", ":"), sort_keys=True, allow_nan=False
        ).encode()
        assert ShaDigest(Payload).hexdigest() == Linked["document_sha256"]
        assert Linked["counts"]["unresolved"] == len(Linked["unresolved"])
        assert Linked["counts"]["records"] > 0
