from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# inline ghost rows need complete count and presence ownership before later model fields
KGhostFields = MappingProxyType(
    {
        "moGhostBodyIdManager_c.FUN_4bf050e0": (
            NativeField("Scalar", "f80", "i32"),
            NativeField("GhostCount", "n", OtherName="fe0", CountValue="objects"),
            NativeField(
                "Repeat",
                "objects",
                BodyValue=(
                    NativeField("Embed", "o", "moGhostBodyObject_c.FUN_4bf05390"),
                ),
                CountValue="n",
                ModeValue="Positive",
            ),
        ),
        "moGhostBodyObject_c.FUN_4bf05390": (
            NativeField("Scalar", "f08", "i32"),
            NativeField("Scalar", "f0c", "i32"),
            NativeField("Scalar", "f10", "i32"),
            NativeField("Scalar", "fc0", "i32"),
            NativeField(
                "Array",
                "fa0",
                "i32",
                BodyValue=(NativeField("Scalar", "v", "i32"),),
                CountValue="nb0",
                ModeValue="Positive",
            ),
            NativeField(
                "Present",
                "has_f50",
                "i32",
                BodyValue=(NativeField("Node", "f50"),),
                CountValue="f50",
                ModeValue="ObjectPresence",
            ),
            NativeField(
                "Array",
                "ff0",
                "i32",
                BodyValue=(NativeField("Embed", "p", "mgPoint_c.restore"),),
                CountValue="nf0",
                ModeValue="Positive",
            ),
        ),
    }
)
