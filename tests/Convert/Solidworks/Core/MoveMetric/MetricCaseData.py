from tests.Convert.Solidworks.Core.InchIndex.OwnerFrame import OwnerFrame
from tests.Convert.Solidworks.Core.InchIndex.ScalarFrame import ScalarFrame


# complete native owner and scalar streams expose cross record binding failures at the reader boundary
def MetricCaseData(ModeName: str) -> tuple[bytes, bytes, bytes]:
    Printed = "13.38" if ModeName == "distinct" else "13.13"
    NativeValue = 0.013375 if ModeName == "distinct" else 0.013125
    OwnerName = "Mismatch" if ModeName == "owner" else "OwnedMove"
    FeatureType = "Datum" if ModeName == "family" else "Body-Move/Copy"
    Extra = (
        f'<Dimension Name="D1">{Printed}</Dimension>'
        if ModeName == "duplicate_xml"
        else ""
    )
    Keywords = f'<Root><Feature id="20" Name="{OwnerName}" Type="{FeatureType}"><Dimension Name="D1">{Printed}</Dimension>{Extra}<Dimension Name="D2">0</Dimension><Dimension Name="D3">0</Dimension></Feature><Feature id="40" Name="OtherOwner" Type="Datum" /></Root>'
    Identity = None if ModeName == "identity" else 1000
    RoleValue = 1 if ModeName == "display_role" else 2
    if ModeName == "wrong_round":
        NativeValue = 0.01312499
    if ModeName == "nonfinite":
        NativeValue = float("nan")
    MainScalar = ScalarFrame("D1", NativeValue, Identity, RoleValue)
    ExtraScalar = (
        ScalarFrame("D1", 0.013125, 1003, 2) if ModeName == "duplicate_scalar" else b""
    )
    Owned = b"" if ModeName == "foreign_owner" else MainScalar
    Foreign = (
        MainScalar if ModeName == "foreign_owner" else ScalarFrame("D1", 0.099, 2000, 2)
    )
    Resolved = (
        OwnerFrame("OwnedMove", 20)
        + Owned
        + ExtraScalar
        + ScalarFrame("D2", 0, 1001, 2)
        + ScalarFrame("D3", 0, 1002, 2)
        + OwnerFrame("OtherOwner", 40)
        + Foreign
    )
    UnitCode = "99" if ModeName == "unit" else "0"
    Places = "" if ModeName == "precision" else "2"
    Metadata = f'<sw:Properties xmlns:sw="http://schemas.openxmlformats.org/officeDocument/2006/SolidworksInformation-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><propertySection name="UserDefinedProperties"><property name="SW_UnitsLinear"><vt:i4>{UnitCode}</vt:i4></property><property name="SW_UnitsLinearDecimalDisplay"><vt:i4>1</vt:i4></property><property name="SW_UnitsLinearDecimalPlaces"><vt:i4>{Places}</vt:i4></property></propertySection></sw:Properties>'
    return Keywords.encode(), Resolved, Metadata.encode()
