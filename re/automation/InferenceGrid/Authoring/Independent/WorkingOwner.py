# SPDX-License-Identifier: MIT
from OperationFields import Require


def WorkingMove(raw):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from interchange import MoveBodyFeature

    document = open_document(raw, source_format="solidworks.sldprt", strict=True,
                             include_brep=False, include_tessellation=False)
    features = [feature for feature in document.feature_timeline
                if isinstance(feature.definition, MoveBodyFeature)]
    Require(len(features) == 1, "ambiguous typed move feature owner")
    owner, = features
    Require(owner.attributes.get("native_type") == "Body-Move/Copy"
            and owner.provenance is not None and len(owner.provenance.spans) == 1,
            "move feature ownership differs")
    span, = owner.provenance.spans
    Require(span.record_kind == "feature-record" and span.stream == "Contents/Config-0-ResolvedFeatures",
            "expected resolved feature record")
    stream = SldprtArchive.from_bytes(raw).streams[span.stream]
    Require(0 < span.length <= 1024 * 1024 and 0 <= span.offset <= len(stream) - span.length,
            "invalid feature span")
    return owner.id, span, stream[span.offset:span.offset + span.length], None
