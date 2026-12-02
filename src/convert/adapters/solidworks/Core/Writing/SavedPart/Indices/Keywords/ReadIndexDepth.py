from decimal import ROUND_HALF_EVEN, Decimal

from convert.adapters.solidworks.Archive.Config.Units.UnitSchemas import (
    KUnitRowClasses,
    KUnitTableClass,
)
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative


# only the first mapped length unit row owns the measured depth display precision
def ReadIndexPrec(LinkValue: NativeLink) -> int:
    Config = LinkValue.ConfigValue
    Table = RequireNative(
        Config.RootValue.FieldsValue.get("f9b8"), KUnitTableClass.NameValue
    )
    RowsValue = NativeRows(Table.FieldsValue.get("items"))
    if len(RowsValue) != len(KUnitRowClasses) or Table.FieldsValue.get("n") != len(
        RowsValue
    ):
        raise ValueError("the saved display index lacks its complete unit table")
    Length = RequireNative(RowsValue[0].get("o"), KUnitRowClasses[0].NameValue)
    Owners = {
        Entry.IndexValue: Entry.EntryValue for Entry in Config.MapValue.EntriesValue
    }
    Digits = Length.FieldsValue.get("f0c")
    if (
        Owners.get(Table.IndexValue or 0) is not Table
        or Owners.get(Length.IndexValue or 0) is not Length
        or type(Digits) is not int
        or not 0 <= Digits <= 8
    ):
        raise ValueError("the saved display index lacks its owned decimal precision")
    return Digits


# the keyword index rounds only the presentation value and retains the native driving depth elsewhere
def ReadIndexDepth(LinkValue: NativeLink, NativeDepth: float) -> Decimal:
    Digits = ReadIndexPrec(LinkValue)
    MmValue = Decimal(str(NativeDepth)) * 1000
    Display = MmValue.quantize(Decimal(1).scaleb(-Digits), rounding=ROUND_HALF_EVEN)
    if not Display.is_finite() or Display <= 0:
        raise ValueError("the saved depth has no positive finite keyword value")
    return Display
