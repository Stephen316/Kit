from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedBodyRules import (
    SavedBodyRules,
)
from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# current resolved owner field order comes from proven serializer rules rather than saved programs
KBodyFields = MappingProxyType(
    {
        "moAtomFeature_c": (
            NativeField("Base", "moModelFeature_c"),
            NativeField("Embed", "f368", "rf.suObArray"),
            NativeField("Embed", "f388", "rf.suObArray"),
            NativeField("Scalar", "has_f3a8", "u16"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f3a8")),
                    ("literal", 0),
                ),
            ),
            NativeField(
                "Branch",
                "",
                BodyValue=(
                    NativeField("Scalar", "has_f528", "i32"),
                    NativeField(
                        "Branch",
                        "",
                        BodyValue=SavedBodyRules(
                            (NativeField("Embed", "f528", "rf.suObArray"),),
                            (NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                        ),
                        ModeValue="Expression",
                        ExpressionValue=(
                            "compare",
                            ("NotEq",),
                            ("lookup", ("scope",), ("literal", "has_f528")),
                            ("literal", 0),
                        ),
                    ),
                    NativeField("Scalar", "has_f530", "i32"),
                    NativeField(
                        "Branch",
                        "",
                        BodyValue=SavedBodyRules(
                            (NativeField("Embed", "f530", "rf.suObArray"),),
                            (NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                        ),
                        ModeValue="Expression",
                        ExpressionValue=(
                            "compare",
                            ("NotEq",),
                            ("lookup", ("scope",), ("literal", "has_f530")),
                            ("literal", 0),
                        ),
                    ),
                    NativeField("Node", "f538", "moAtom_c"),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "Not",
                    (
                        "select",
                        ("compare", ("Eq",), ("literal", 1), ("literal", 0)),
                        (
                            "compare",
                            ("Eq",),
                            (
                                "lookup_or",
                                ("context",),
                                ("literal", "conditions"),
                                ("literal", 0),
                            ),
                            ("literal", 0),
                        ),
                        (
                            "compare",
                            ("NotEq",),
                            (
                                "BitAnd",
                                (
                                    "lookup_or",
                                    ("context",),
                                    ("literal", "conditions"),
                                    ("literal", 0),
                                ),
                                ("literal", 1),
                            ),
                            ("literal", 0),
                        ),
                    ),
                ),
            ),
            NativeField(
                "Branch",
                "",
                OtherValue=SavedBodyRules(
                    (
                        NativeField(
                            "Branch",
                            "",
                            OtherValue=(
                                NativeField(
                                    "Array",
                                    "f498",
                                    "i32",
                                    BodyValue=(NativeField("Scalar", "v", "i32"),),
                                    CountValue="n494",
                                    ModeValue="Positive",
                                ),
                            ),
                            ModeValue="Expression",
                            ExpressionValue=(
                                "compare",
                                ("NotEq",),
                                (
                                    "BitAnd",
                                    (
                                        "lookup_or",
                                        ("context",),
                                        ("literal", "conditions"),
                                        ("literal", 0),
                                    ),
                                    ("literal", 8192),
                                ),
                                ("literal", 0),
                            ),
                        ),
                    ),
                    (
                        NativeField(
                            "Branch",
                            "",
                            OtherValue=(
                                NativeField(
                                    "Array",
                                    "f498",
                                    "i32",
                                    BodyValue=(
                                        NativeField(
                                            "Fail", "alternate moAtomFeature_c f498"
                                        ),
                                    ),
                                    CountValue="n494",
                                    ModeValue="Positive",
                                ),
                            ),
                            ModeValue="Expression",
                            ExpressionValue=(
                                "compare",
                                ("NotEq",),
                                (
                                    "BitAnd",
                                    (
                                        "lookup_or",
                                        ("context",),
                                        ("literal", "conditions"),
                                        ("literal", 0),
                                    ),
                                    ("literal", 8192),
                                ),
                                ("literal", 0),
                            ),
                        ),
                    ),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    (
                        "BitAnd",
                        (
                            "lookup_or",
                            ("context",),
                            ("literal", "conditions"),
                            ("literal", 0),
                        ),
                        ("literal", 1),
                    ),
                    ("literal", 0),
                ),
            ),
            NativeField("Scalar", "f540", "i32"),
            NativeField("Scalar", "has_f548", "i32"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f548")),
                    ("literal", 0),
                ),
            ),
            NativeField("Scalar", "f544", "i32"),
            NativeField("Scalar", "has_f4a8", "u16"),
            NativeField(
                "Branch",
                "",
                BodyValue=SavedBodyRules(
                    (NativeField("Embed", "f4a8", "moBodyChooser_c"),),
                    (NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f4a8")),
                    ("literal", 0),
                ),
            ),
            NativeField("Scalar", "f4a0", "u16"),
            NativeField("Scalar", "has_f4b0", "u16"),
            NativeField(
                "Branch",
                "",
                BodyValue=SavedBodyRules(
                    (NativeField("Embed", "f4b0", "moBodyChooser_c"),),
                    (NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f4b0")),
                    ("literal", 0),
                ),
            ),
            NativeField("Scalar", "f4b8", "i32"),
            NativeField("Scalar", "has_f4c0", "u16"),
            NativeField(
                "Branch",
                "",
                BodyValue=SavedBodyRules(
                    (NativeField("Embed", "f4c0", "moBodyChooser_c"),),
                    (NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f4c0")),
                    ("literal", 0),
                ),
            ),
            NativeField("Scalar", "has_f4c8", "u16"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f4c8")),
                    ("literal", 0),
                ),
            ),
            NativeField("Scalar", "f578", "i32"),
            NativeField("Scalar", "has_f550", "i32"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f550")),
                    ("literal", 0),
                ),
            ),
            NativeField(
                "Branch",
                "",
                BodyValue=(
                    NativeField("Scalar", "has_f3d0", "i32"),
                    NativeField(
                        "Branch",
                        "",
                        BodyValue=SavedBodyRules(
                            (
                                NativeField("Node", "f3d0", "moPMarkRecord_c"),
                                NativeField("Scalar", "f3c0", "i32"),
                                NativeField("Scalar", "f3c8", "i32"),
                                NativeField("Scalar", "f580", "i32"),
                            ),
                            (NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                        ),
                        ModeValue="Expression",
                        ExpressionValue=(
                            "compare",
                            ("NotEq",),
                            ("lookup", ("scope",), ("literal", "has_f3d0")),
                            ("literal", 0),
                        ),
                    ),
                ),
                ModeValue="Expression",
                ExpressionValue=(
                    "Or",
                    (
                        "compare",
                        ("Eq",),
                        (
                            "lookup_or",
                            ("context",),
                            ("literal", "conditions"),
                            ("literal", 0),
                        ),
                        ("literal", 0),
                    ),
                    (
                        "compare",
                        ("NotEq",),
                        (
                            "BitAnd",
                            (
                                "lookup_or",
                                ("context",),
                                ("literal", "conditions"),
                                ("literal", 0),
                            ),
                            ("literal", 4194304),
                        ),
                        ("literal", 0),
                    ),
                ),
            ),
            NativeField("Scalar", "f5d0", "i32"),
            NativeField(
                "Array",
                "f678",
                "i32",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c f678"),),
                CountValue="n678",
                ModeValue="Positive",
            ),
            NativeField(
                "Array",
                "f5d8",
                "i32",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c f5d8"),),
                CountValue="n5d8",
                ModeValue="Positive",
            ),
            NativeField(
                "Array",
                "f400",
                "i32",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c f400"),),
                CountValue="n400",
                ModeValue="Positive",
            ),
            NativeField("Scalar", "f490", "i32"),
            NativeField(
                "Array",
                "f3e0",
                "u32",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c f3e0"),),
                CountValue="n3e0",
            ),
            NativeField("Scalar", "has_f6a8", "i32"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c Branch"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "has_f6a8")),
                    ("literal", 0),
                ),
            ),
            NativeField(
                "Array",
                "f610",
                "i32",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c f610"),),
                CountValue="n610",
                ModeValue="Positive",
            ),
            NativeField(
                "Array",
                "f620",
                "i32",
                BodyValue=(NativeField("Fail", "alternate moAtomFeature_c f620"),),
                CountValue="n620",
                ModeValue="Positive",
            ),
            NativeField("Scalar", "f6bc", "i32"),
        ),
        "moBodyFeature_c": (
            NativeField("Base", "moAtomFeature_c"),
            NativeField("Node", "f6e0", "moAsmFeatData_c"),
            NativeField(
                "Branch",
                "",
                OtherValue=(NativeField("Node", "f758", "moCompFeature_c"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    (
                        "BitAnd",
                        (
                            "lookup_or",
                            ("context",),
                            ("literal", "conditions"),
                            ("literal", 0),
                        ),
                        ("literal", 1),
                    ),
                    ("literal", 0),
                ),
            ),
            NativeField("Embed", "f780", "rf.suObArray"),
            NativeField("Scalar", "f7a0", "i32"),
        ),
        "moDefaultRefPlnData_c": (
            NativeField("Base", "moRefPlnData_c.serializePlaneData"),
        ),
        "moRefGeom_c": (
            NativeField("Base", "moAtomFeature_c"),
            NativeField("Embed", "f6c0", "mgPoint_c.restore"),
            NativeField("Scalar", "f6dc", "i32"),
            NativeField("Scalar", "f6e0", "i32"),
            NativeField("Node", "f6e8", "moFeatureRefWrapper_c"),
            NativeField("Scalar", "f6f0", "i32"),
        ),
        "moRefPlane_c": (
            NativeField("Base", "moRefGeom_c"),
            NativeField("Node", "f6f8", "moRefPlnData_c"),
        ),
        "moRefPlane_c.SerializeXmlData": (
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Base", "moFeature_c.SerializeXmlData"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("NotEq",),
                    ("lookup", ("scope",), ("literal", "f08")),
                    ("USub", ("literal", 1)),
                ),
            ),
        ),
        "moRefPlnData_c.serializePlaneData": (
            NativeField("Embed", "root", "mgPoint_c.restore"),
            NativeField("Embed", "normal", "mgVector_c.restore"),
            NativeField("Embed", "f20", "mgXform_c.restore"),
            NativeField("Scalar", "b0", "f64"),
            NativeField("Scalar", "b1", "f64"),
            NativeField("Scalar", "b2", "f64"),
            NativeField("Scalar", "b3", "f64"),
            NativeField("Node", "f48", "moCompEdge_c"),
            NativeField("Scalar", "f50", "i32"),
            NativeField("Scalar", "f54", "i32"),
            NativeField("Scalar", "f58", "i32"),
            NativeField("Scalar", "old_e5", "u8"),
            NativeField(
                "Branch",
                "",
                BodyValue=(NativeField("Embed", "display_root", "mgPoint_c.restore"),),
                ModeValue="Expression",
                ExpressionValue=(
                    "compare",
                    ("In",),
                    ("class_of", ("node",)),
                    ("sequence", (("literal", "moDefaultRefPlnData_c"),)),
                ),
            ),
            NativeField("Scalar", "f5c", "i32"),
            NativeField("Scalar", "f60", "i32"),
            NativeField("Scalar", "f64", "u16"),
            NativeField("Node", "f68", "moCompFaceMeshFacetFin_c"),
            NativeField("Node", "f70", "moRefAxis_c"),
            NativeField("Node", "f78", "moCompSketchEntHandle_c"),
        ),
    }
)
