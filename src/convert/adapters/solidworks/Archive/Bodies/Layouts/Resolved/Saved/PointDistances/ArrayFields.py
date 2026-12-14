from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.PointDistances.DistanceRules import (
    DistanceRules,
)
from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# counted dimension arrays admit only the concrete class exercised by the preserved controls
KPointDistanceArray = DistanceRules(
    (
        NativeField("Node", "d", "sgValG2Dim"),
        NativeField(
            "Branch",
            "",
            BodyValue=(
                NativeField("Fail", "unsupported concrete point distance class"),
            ),
            ModeValue="Expression",
            ExpressionValue=(
                "compare",
                ("NotEq",),
                ("class_of", ("lookup", ("scope",), ("literal", "d"))),
                ("literal", "sgPntPntDist"),
            ),
        ),
    )
)
