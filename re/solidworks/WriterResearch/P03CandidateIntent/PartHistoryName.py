from hashlib import sha256
from json import dumps

from interchange.document.Models.DocumentModel import CadDocument

HISTORY_NAME_KEY = "solidworks.model_header_history_name"
VISIBLE_SKETCHES_KEY = "solidworks.model_header_visible_sketches"


def history_name(document: CadDocument) -> str | None:
    if HISTORY_NAME_KEY not in document.metadata:
        return None
    name = document.metadata[HISTORY_NAME_KEY]
    if type(name) is not str or not name or "\0" in name:
        raise ValueError("ModelHeader history name requires a nonempty native string")
    return name


def bind_source_history(request_bytes: bytes, request_sha256: str, source: bytes) -> bytes:
    """Derive the root history name from the source bound to a P03 request."""
    return _bind_source_field(request_bytes, request_sha256, source, HISTORY_NAME_KEY)


def visible_sketches(document: CadDocument) -> bool | None:
    if VISIBLE_SKETCHES_KEY not in document.metadata:
        return None
    value = document.metadata[VISIBLE_SKETCHES_KEY]
    if type(value) is not bool:
        raise ValueError("ModelHeader visible sketch state requires a Boolean")
    return value


def bind_source_sketch_visibility(
    request_bytes: bytes, request_sha256: str, source: bytes
) -> bytes:
    """Derive the document header visibility from the bound source."""
    return _bind_source_field(request_bytes, request_sha256, source, VISIBLE_SKETCHES_KEY)


def _bind_source_field(
    request_bytes: bytes, request_sha256: str, source: bytes, key: str
) -> bytes:
    from .CheckP03CandidateIntent import target_document
    from EncoderRoundTrip.Artifacts import canonical_json
    from HeaderLogs import ReadHeaderLogs
    from HeaderSelf import ReadHeaderSelf
    from HeaderTail import ReadHeaderTail
    from SemanticComparison import bounded_json
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Container import SldprtArchive

    is_history = key == HISTORY_NAME_KEY
    label = "history" if is_history else "visible sketch state"
    property_name = "history name" if is_history else label
    read_value = history_name if is_history else visible_sketches
    if sha256(request_bytes).hexdigest() != request_sha256:
        raise ValueError(f"P03 {label} request does not match the retained SHA-256")
    document, _ = target_document(request_bytes)
    record = bounded_json(request_bytes)
    evidence = record.get("source_evidence")
    if (
        not isinstance(evidence, dict)
        or evidence.get("source_sha256") != sha256(source).hexdigest()
    ):
        raise ValueError(f"P03 {label} source does not match the bound archive SHA-256")
    archive = SldprtArchive.from_bytes(source)
    header = archive.require("Contents/Config-0-ModelHeader")
    if header != archive.require("Header2"):
        raise ValueError(f"P03 {label} requires matching ModelHeader copies")
    generation = ContainerMo(archive.streams)
    cursor, logs = ReadHeaderLogs(header, generation)
    if is_history:
        value = logs.Revisions[0].Name
    else:
        ReadHeaderSelf(cursor, generation)
        value = ReadHeaderTail(cursor, generation).VisibleSketches
    existing = read_value(document)
    if existing is not None and existing != value:
        raise ValueError(f"P03 target {property_name} disagrees with the source owner")
    wire = bounded_json(record["target_document"])
    metadata = wire.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("P03 target requires a document metadata object")
    wire["metadata"] = {**metadata, key: value}
    target = dumps(wire, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
    if read_value(CadDocument.from_json(target)) != value:
        raise ValueError(f"P03 target did not retain the source {property_name}")
    return canonical_json(
        {
            **record,
            "target_document": target,
            "target_json_sha256": sha256(target.encode("utf-8")).hexdigest(),
        }
    )
