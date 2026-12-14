from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.PointDistances.BodyFields import (
    KPointDistanceBody,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.PointDistances.DistanceRules import (
    DistanceRules,
)
from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# the concrete saved class shares the exact serializer proven for its value dimension base
KSavedPointDistances = MappingProxyType(
    {
        "moSkDimHandleValG2_c": DistanceRules(
            (NativeField("Base", "moSkDimHandle_c.Serialize"),)
        ),
        "sgPntPntDist": DistanceRules(KPointDistanceBody),
    }
)
