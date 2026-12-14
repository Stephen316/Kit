from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# loader ordered point distance fields retain wire words independently of runtime zero fixups
KPointDistanceBody = (
    NativeField("Base", "sk.sgValDim.FUN_4c59ea80"),
    NativeField("Node", "h1", "sgEntHandle"),
    NativeField("Node", "h2", "sgEntHandle"),
    NativeField("Scalar", "f180", "u16"),
    NativeField("Scalar", "f184", "u16"),
    NativeField("Scalar", "f1b8", "u16"),
    NativeField("Scalar", "f1bc", "u16"),
    NativeField("Node", "plane", "sg3DPlaneHandle"),
    NativeField(
        "Branch",
        "",
        BodyValue=(
            NativeField("Fail", "non-null point distance planes are unsupported"),
        ),
        ModeValue="Expression",
        ExpressionValue=(
            "compare",
            ("NotEq",),
            ("lookup", ("scope",), ("literal", "plane")),
            ("literal", None),
        ),
    ),
    NativeField("Embed", "direction", "mgVector_c.restore"),
)
