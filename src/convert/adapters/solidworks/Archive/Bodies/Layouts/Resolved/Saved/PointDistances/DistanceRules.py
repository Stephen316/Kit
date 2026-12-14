from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField


# saved distance records need the measured source generation before any new body bytes are read
def DistanceRules(FieldsValue: tuple[NativeField, ...]) -> tuple[NativeField, ...]:
    return (
        NativeField(
            "Branch",
            "saved_point_distances_v19000",
            BodyValue=FieldsValue,
            OtherValue=(
                NativeField(
                    "Fail", "point distances require saved source generation 19000"
                ),
            ),
            ModeValue="Context",
        ),
    )
