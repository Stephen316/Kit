from dataclasses import dataclass as MakeDataClass

from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from convert.Formats.Fusion.GeometryCodec.CylinderBody import CylinderBody


# the solved envelope keeps wire stations separate from millimeter geometry inputs
@MakeDataClass(frozen=True, slots=True)
class SpanPlan:
    SpecValue: DocumentSpec
    Cylinder: CylinderBody
    LowerCm: float
    UpperCm: float
