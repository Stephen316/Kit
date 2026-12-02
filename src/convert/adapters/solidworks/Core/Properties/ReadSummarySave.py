from datetime import datetime as DateTime

from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.CheckPropText import (
    CheckPropText,
)
from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.PropertyNames import (
    KSummaryNamespaces,
)
from convert.adapters.solidworks.Core.Properties.ReadPropRoot import ReadPropRoot

# exact native defaults identify save provenance separately from authored summary fields
KSaveFields = (
    ("last_modified_by", "{" + KSummaryNamespaces["xmlns:dc"] + "}lastModifiedBy"),
    ("created_utc", "{" + KSummaryNamespaces["xmlns:dcterms"] + "}created"),
    ("modified_utc", "{" + KSummaryNamespaces["xmlns:dcterms"] + "}modified"),
)


# this inspection path does not project the independently gated literal properties
def ReadSummarySave(BufferValue: bytes) -> dict[str, str] | None:
    try:
        RootValue = ReadPropRoot(BufferValue)
        if (
            RootValue.tag != "{" + KSummaryNamespaces["xmlns:cp"] + "}coreProperties"
            or RootValue.attrib
            or tuple(ChildValue.tag for ChildValue in RootValue)
            != tuple(TagValue for _, TagValue in KSaveFields)
            or any(ChildValue.attrib or len(ChildValue) for ChildValue in RootValue)
        ):
            return None
        Values = tuple(CheckPropText(ChildValue.text) for ChildValue in RootValue)
        for Stamp in Values[1:]:
            DateValue = DateTime.fromisoformat(Stamp)
            if (
                not Stamp.endswith("Z")
                or DateValue.isoformat(timespec="seconds").removesuffix("+00:00") + "Z"
                != Stamp
            ):
                return None
    except (SyntaxError, ValueError):
        return None
    return {
        FieldName: RawValue
        for (FieldName, _), RawValue in zip(KSaveFields, Values, strict=True)
    }
