from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.ReadGeometry import ReadGeometry
from convert.Formats.Fusion.BrepCodec.Topology.OffsetRecord import OffsetRecord
from convert.Formats.Fusion.BrepCodec.Topology.RegionGeometry import BuildCarriers
from convert.Formats.Fusion.BrepCodec.Topology.RegionTopology import BuildRegion
from convert.Formats.Fusion.BrepCodec.Wire.EmitBrepHeader import EmitBrepHeader
from convert.Formats.Fusion.BrepCodec.Wire.EmitBrepRows import EmitBrepRows
from convert.Formats.Fusion.GeometryCodec.CylinderBody import CylinderBody
from convert.Formats.Fusion.GeometryCodec.CylinderRecords import BuildRecords
from convert.Formats.Fusion.GeometryCodec.EncodeSmbName import EncodeSmbName
from convert.Formats.Fusion.GeometryCodec.EntityRef import EntityRef
from convert.Formats.Fusion.GeometryCodec.GeometryStamp import GeometryStamp
from convert.Formats.Fusion.GeometryCodec.MakeRecord import MakeRecord


# separate sheet roots keep selected profile geometry independent of physical cap stations
def BuildSpanTopo(
    Model: CylinderBody, Stamp: GeometryStamp, Width: int
) -> GeometryState:
    Solid = BuildRecords(Model)
    Planar = CylinderBody(Model.Radius, Model.Height, (*Model.BasePoint[:2], 0.0))
    Carriers = BuildCarriers(Planar)
    Profile = len(Solid) + 2
    ProfileRows = BuildRegion(2, Profile, True)
    Sketch = Profile + len(ProfileRows) + len(Carriers)
    Records = (
        Solid[0],
        OffsetRecord(Solid[1]),
        MakeRecord("body", (EntityRef(Profile), EntityRef(-1), EntityRef(-1))),
        MakeRecord("body", (EntityRef(Sketch), EntityRef(-1), EntityRef(-1))),
        *(OffsetRecord(Record) for Record in Solid[2:]),
        *ProfileRows,
        *Carriers,
        *BuildRegion(3, Sketch, False),
        *Carriers,
    )
    return ReadGeometry(
        EmitBrepHeader(Stamp, 4, False, 10.0, Width)
        + EmitBrepRows(Records)
        + EncodeSmbName("End-of-ASM-data")
    )
