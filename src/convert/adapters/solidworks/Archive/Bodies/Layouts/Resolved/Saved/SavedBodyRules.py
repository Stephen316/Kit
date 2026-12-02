from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField


# the saved reader keeps cold field refusals out of its separately admitted branches
def SavedBodyRules(
    SavedFields: tuple[NativeField, ...], ColdFields: tuple[NativeField, ...]
) -> tuple[NativeField, ...]:
    return (
        NativeField(
            "Branch",
            "cmgr_f658",
            BodyValue=SavedFields,
            OtherValue=ColdFields,
            ModeValue="Context",
        ),
    )
