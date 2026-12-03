from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.JournalEntity import KJournalEntity


# the prepared native journal and snapshot must retain the exact binary64 driver stations
def CheckSpanCaps(
    Records: tuple[KJournalEntity, ...], LowerCm: float, UpperCm: float, HasSheets: bool
) -> None:
    Expected = sorted(
        (LowerCm.hex(), UpperCm.hex()) + (((0.0).hex(),) * 2 if HasSheets else ())
    )
    for Carrier in (PlaneNode, EllipseNode, PointNode):
        Actual = sorted(
            (
                Record.PositionCm[2]
                if isinstance(Record, PointNode)
                else Record.OriginCm[2]
            ).hex()
            for Record in Records
            if isinstance(Record, Carrier)
        )
        if Actual != Expected:
            raise ValueError(
                "Prepared Fusion span cap carriers disagree with exact native stations"
            )
