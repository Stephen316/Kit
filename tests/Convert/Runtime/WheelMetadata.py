from email.parser import BytesParser as MailParser
from email.policy import default as DefaultPolicy
from zipfile import ZipFile


# wheel metadata must constrain runtime requirements and keep entry points deterministic
def CheckWheelMeta(ArchiveData: ZipFile, EntryNames: tuple[str, ...]) -> None:
    WheelName = next(
        NameValue for NameValue in EntryNames if NameValue.endswith("/WHEEL")
    )
    MetadataName = next(
        NameValue for NameValue in EntryNames if NameValue.endswith("/METADATA")
    )
    EntryPointName = next(
        NameValue for NameValue in EntryNames if NameValue.endswith("/entry_points.txt")
    )
    WheelMetadata = ArchiveData.read(WheelName).decode("utf-8")
    assert "Root-Is-Purelib: true" in WheelMetadata
    assert "Tag: py3-none-any" in WheelMetadata
    MetadataInfo = MailParser(policy=DefaultPolicy).parsebytes(
        ArchiveData.read(MetadataName)
    )
    RequirementList = tuple(MetadataInfo.get_all("Requires-Dist", ()))
    ExtraNames = tuple(MetadataInfo.get_all("Provides-Extra", ()))
    ExtraMarkers = {
        MarkerText
        for ExtraName in ExtraNames
        for MarkerText in (f"extra == '{ExtraName}'", f'extra == "{ExtraName}"')
    }
    assert tuple(
        RequirementText
        for RequirementText in RequirementList
        if not any(
            MarkerText in RequirementText.partition(";")[2]
            for MarkerText in ExtraMarkers
        )
    ) == ("defusedxml==0.7.1",)
    assert ArchiveData.read(EntryPointName).decode("utf-8") == (
        "[console_scripts]\nkit = KitCli.MainEntry:MainEntry\n\n"
        "[kit]\nconvert = convert:convert\n"
    )
