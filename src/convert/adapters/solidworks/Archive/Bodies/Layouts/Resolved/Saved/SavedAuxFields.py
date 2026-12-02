from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# saved auxiliary folders and data objects keep their own inherited types and layout
KSavedAuxFields = MappingProxyType(
    {
        "moFtrFolder_c": (
            NativeField("Base", "moFolder_c"),
            NativeField("Node", "f388", "moFtrFolder_c"),
            NativeField("Scalar", "f37c", "i32"),
            NativeField("Scalar", "f394", "i32"),
            NativeField(
                "Virtual",
                "",
                BodyValue=(NativeField("Scalar", "f378", "i32"),),
                ModeValue="Flag",
                MaskValue=2624,
            ),
            NativeField("Scalar", "f39c", "i32"),
        ),
        "moNotesAreaFtrFolder_c": (NativeField("Base", "moFtrFolder_c"),),
        "moPartConfiguration_c.SerializeMBSMDataObjects": (
            NativeField(
                "Array",
                "fcd8",
                "u32",
                BodyValue=(
                    NativeField("Scalar", "key", "i32"),
                    NativeField("Node", "o"),
                ),
                CountValue="n",
            ),
        ),
    }
)
