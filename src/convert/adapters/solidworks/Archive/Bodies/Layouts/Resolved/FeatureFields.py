from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedBodyRules import (
    SavedBodyRules,
)
from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# current resolved owner field order comes from proven serializer rules rather than saved programs
KFeatureFields = MappingProxyType(
    {
        "moEndSpec_c": (
            NativeField("Node", "f138", "moDirectionSpec_c"),
            NativeField("Scalar", "f08", "i32"),
            NativeField("Scalar", "f88", "i32"),
            NativeField("Scalar", "f8c", "i32"),
            NativeField("Node", "f90"),
            NativeField("Scalar", "f0c", "i32"),
            NativeField("Scalar", "f10", "i32"),
            NativeField("Node", "f18", "moDisplayDim_c"),
            NativeField("Node", "f20", "moDisplayDim_c"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("Eq",),
                    ("lookup", ("scope",), ("literal", "f0c")),
                    ("literal", 3),
                ),
            ),
            NativeField("Scalar", "has_f28", "u8"),
            NativeField(
                "Branch",
                "",
                BodyValue=SavedBodyRules(
                    (NativeField("Embed", "f28", "rf.suObArray"),),
                    (NativeField("Fail", "alternate moEndSpec_c Branch"),),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f28")),
                    ("literal", 0),
                ),
            ),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("Eq",),
                    ("lookup", ("scope",), ("literal", "f10")),
                    ("literal", 3),
                ),
            ),
            NativeField("Scalar", "has_f48", "u8"),
            NativeField(
                "Branch",
                "",
                BodyValue=SavedBodyRules(
                    (NativeField("Embed", "f48", "rf.suObArray"),),
                    (NativeField("Fail", "alternate moEndSpec_c Branch"),),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f48")),
                    ("literal", 0),
                ),
            ),
            NativeField("Scalar", "fa0", "f64"),
            NativeField("Scalar", "fb8", "i32"),
            NativeField("Scalar", "fbc", "i32"),
            NativeField("Scalar", "fc0", "i32"),
            NativeField("Scalar", "fc4", "i32"),
            NativeField("Scalar", "fb0", "i32"),
            NativeField("Scalar", "fb4", "i32"),
            NativeField("Node", "fc8", "moDisplayDim_c"),
            NativeField("Node", "fd0", "moDisplayDim_c"),
            NativeField("Scalar", "fa8", "i32"),
            NativeField("Scalar", "fac", "i32"),
            NativeField("Scalar", "fd8", "i32"),
            NativeField("Scalar", "fdc", "i32"),
            NativeField("Embed", "fe0", "rf.suObArray"),
            NativeField("Embed", "f100", "rf.suObArray"),
            NativeField("Scalar", "f128", "i32"),
            NativeField("Scalar", "f12c", "i32"),
            NativeField("Scalar", "f130", "i32"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("Eq",),
                    ("lookup", ("scope",), ("literal", "f0c")),
                    ("literal", 7),
                ),
            ),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("Eq",),
                    ("lookup", ("scope",), ("literal", "f10")),
                    ("literal", 7),
                ),
            ),
            NativeField("Node", "f140", "moFromEndSpec_c"),
            NativeField("Scalar", "f148", "i32"),
            NativeField("Scalar", "f14c", "i32"),
            NativeField("Scalar", "f150", "i32"),
            NativeField("Scalar", "f154", "i32"),
            NativeField("Scalar", "f158", "i32"),
        ),
        "moExtrusion_c": (
            NativeField("Base", "moBodyFeature_c"),
            NativeField("Node", "f818", "moEndSpec_c"),
            NativeField("Scalar", "f838", "f64"),
            NativeField("Scalar", "f810", "i32"),
        ),
        "moFavoriteHandle_c": (
            NativeField("Scalar", "f08", "i32"),
            NativeField("Scalar", "f0c", "i32"),
            NativeField("Scalar", "f10", "u32"),
        ),
        "moFromEndSpec_c": (
            NativeField("Scalar", "t", "i32"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moFromEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("In",),
                    ("lookup", ("scope",), ("literal", "t")),
                    ("sequence", (("literal", 1), ("literal", 2))),
                ),
            ),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moFromEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("Eq",),
                    ("lookup", ("scope",), ("literal", "t")),
                    ("literal", 5),
                ),
            ),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moFromEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("Eq",),
                    ("lookup", ("scope",), ("literal", "t")),
                    ("literal", 4),
                ),
            ),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moFromEndSpec_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("Eq",),
                    ("lookup", ("scope",), ("literal", "t")),
                    ("literal", 3),
                ),
            ),
        ),
    }
)
