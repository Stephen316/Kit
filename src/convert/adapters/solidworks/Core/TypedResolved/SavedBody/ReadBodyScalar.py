from collections.abc import Mapping

from convert.adapters.solidworks.Archive.Partition.RequireXmt import RequireXmt
from convert.adapters.solidworks.Archive.Partition.XmtNode import XmtNode


# cross stream body matching must use declared native integer fields in their original domains
def ReadBodyScalar(
    NodesValue: Mapping[int, XmtNode],
    Attributes: Mapping[str, XmtNode],
    NameValue: str,
    FieldIndex: int,
) -> int:
    Attribute = Attributes[NameValue]
    Definition = RequireXmt(NodesValue, Attribute.Integer("definition"), 80)
    ExpectedTypes = (1,) if FieldIndex == 0 else (9, 1)
    FieldsValue = Attribute.Indexes("fields")
    if (
        Definition.Integer("type_id") != 9000
        or Definition.Indexes("fields") != ExpectedTypes
        or len(FieldsValue) != len(ExpectedTypes)
        or (FieldIndex == 1 and FieldsValue[0] != 0)
    ):
        raise ValueError("native body tracking field has an unqualified type")
    Values = RequireXmt(NodesValue, FieldsValue[FieldIndex], 82).Indexes("values")
    if len(Values) != 1:
        raise ValueError("native body tracking field is not a scalar")
    return Values[0]
