from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# saved history and chooser fields retain the configuration and selection aliases
KSavedPickFields = MappingProxyType(
    {
        "moBBoxCenterData_c": (
            NativeField("Scalar", "f08", "i32"),
            NativeField("Embed", "f10", "mgPoint_c.restore"),
            NativeField("Scalar", "f28", "f64"),
        ),
        "moBodyChooser_c": (
            NativeField("Embed", "f48", "rf.suObArray"),
            NativeField("Node", "f68", "moAtomFeature_c"),
        ),
        "moHistoryFeatItemData_c": (
            NativeField("Base", "moNode_c"),
            NativeField("Node", "f48", "moCompFeature_c"),
        ),
        "moPerBodyChooserData_c": (
            NativeField("Embed", "f08", "rf.suObArray"),
            NativeField("Embed", "f28", "rf.suObArray"),
            NativeField("Embed", "f48", "rf.suObArray"),
            NativeField("Scalar", "f68", "i32"),
            NativeField("Scalar", "f6c", "i32"),
            NativeField("Embed", "f78", "su_CDWordArray"),
            NativeField("Scalar", "f70", "i32"),
        ),
    }
)
