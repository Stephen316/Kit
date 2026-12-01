from json import loads as LoadJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import addaudithook as AddAuditHook
from sys import executable as KPythonPath

import pytest as Pytest

from convert.adapters import AdapterInfo, AdapterRegistry, WriteOptions
from convert.api.ApiContext import GetRegistry
from convert.Commands.MainEntry import MainEntry
from convert.Formats.Fusion.DocumentCodec.EmitDocument import EmitDocument
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from interchange.Enums.EnumDocument import Capability
from tests.Convert.Registry.RegistryPolicyTests import BundleAdapter
from tests.Convert.Registry.RegistryTestSupport import BuildSource


# both boundaries need the ordinary registry to stage the primary file and one companion
def MakeBundle() -> AdapterRegistry:
    RegistryData = AdapterRegistry()
    RegistryData.register(
        BundleAdapter(
            AdapterInfo(
                "format.bundle",
                "Filesystem bundle",
                "1",
                (".bundle",),
                capabilities=frozenset(Capability),
                native_capabilities=frozenset(Capability),
            ),
            Requirements=(),
        )
    )
    return RegistryData


# a fresh command process can exercise the shared boundary with a registered bundle format
def RunBundleCli() -> int:
    GetRegistry().register(MakeBundle().GetWriter("format.bundle"))
    return MainEntry()


# an overwrite refusal must preserve existing output and unrelated files under a companion name
def CheckBundleDir(TmpPath: FilePath) -> None:
    Source = TmpPath / "source.f3d"
    Target = TmpPath / "target.bundle"
    Component = TmpPath / "component.bin"
    Component.mkdir()
    Existing = Component / "keep.txt"
    Original = EmitDocument(
        DocumentSpec(
            "Bundle case",
            "height",
            17.0,
            ProfileKind="rectangle",
            ConstrainRectangle=True,
        )
    )
    _ = Source.write_bytes(Original)
    _ = Target.write_bytes(b"original bundle")
    _ = Existing.write_bytes(b"unrelated companion contents")
    Outcome = RunProcess(
        (
            KPythonPath,
            "-c",
            "from tests.Convert.Registry.RegistryRaceTests import RunBundleCli; "
            + "raise SystemExit(RunBundleCli())",
            "convert",
            str(Source),
            str(Target),
            "--from",
            "fusion.f3d",
            "--overwrite",
            "--json",
        ),
        cwd=FilePath(__file__).resolve().parents[3],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert Outcome.returncode == 1, Outcome.stdout + Outcome.stderr
    assert Outcome.stdout == ""
    Failure = LoadJson(Outcome.stderr)
    assert Failure["error"] == "IsADirectoryError"
    assert "component.bin" in Failure["message"]
    assert Source.read_bytes() == Original
    assert Target.read_bytes() == b"original bundle"
    assert Existing.read_bytes() == b"unrelated companion contents"
    assert set(TmpPath.iterdir()) == {Source, Target, Component}


# a peer that creates the companion during publication owns its data after rollback
def CheckFileRace(TmpPath: FilePath) -> None:
    RegistryData = MakeBundle()
    TargetPath = TmpPath / "fresh.bundle"
    PeerPath = TmpPath / "component.bin"
    IsActive = True
    HasCreated = False

    # inject a new file after the entire bundle has passed its initial conflict scan
    def CreatePeer(EventName: str, Arguments: tuple[object, ...]) -> None:
        nonlocal HasCreated
        if (
            IsActive
            and not HasCreated
            and EventName in ("os.rename", "os.link")
            and str(Arguments[1]) == str(TargetPath)
        ):
            HasCreated = True
            with PeerPath.open("xb") as OutputFile:
                _ = OutputFile.write(b"peer component")

    AddAuditHook(CreatePeer)
    try:
        with Pytest.raises(FileExistsError):
            _ = RegistryData.write(BuildSource(), TargetPath, format_id="format.bundle")
    finally:
        IsActive = False
    assert HasCreated and not TargetPath.exists()
    assert PeerPath.read_bytes() == b"peer component"
    assert tuple(TmpPath.iterdir()) == (PeerPath,)


# a directory that appears during backup must return to its original path with its contents
def CheckBundleRace(TmpPath: FilePath) -> None:
    RegistryData = MakeBundle()
    Target = TmpPath / "saved.bundle"
    Component = TmpPath / "component.bin"
    Existing = Component / "keep.txt"
    _ = Target.write_bytes(b"original bundle")
    _ = Component.write_bytes(b"old companion file")
    IsActive = True
    HasChanged = False

    # the peer directory must arrive after preflight but before the filesystem moves the companion
    def ChangeKind(EventName: str, Arguments: tuple[object, ...]) -> None:
        nonlocal HasChanged
        if (
            IsActive
            and not HasChanged
            and EventName == "os.rename"
            and Arguments[0] == str(Component)
            and FilePath(str(Arguments[1])).parent.name == ".kit-backup"
        ):
            HasChanged = True
            Component.unlink()
            Component.mkdir()
            _ = Existing.write_bytes(b"peer directory contents")

    AddAuditHook(ChangeKind)
    try:
        with Pytest.raises(IsADirectoryError, match="component.bin"):
            _ = RegistryData.write(
                BuildSource(),
                Target,
                format_id="format.bundle",
                options=WriteOptions(overwrite=True),
            )
    finally:
        IsActive = False
    assert HasChanged
    assert Target.read_bytes() == b"original bundle"
    assert Existing.read_bytes() == b"peer directory contents"
    assert set(TmpPath.iterdir()) == {Target, Component}


# incomplete backup must restore every earlier file before staging cleanup deletes temporary data
def CheckBackup(TmpPath: FilePath) -> None:
    RegistryData = MakeBundle()
    TargetPath = TmpPath / "saved.bundle"
    ChildPath = TmpPath / "component.bin"
    _ = TargetPath.write_bytes(b"original parent")
    _ = ChildPath.write_bytes(b"original child")
    IsActive = True

    # fail the second backup after replacing the first original path
    def DenyBackup(EventName: str, Arguments: tuple[object, ...]) -> None:
        if (
            IsActive
            and EventName == "os.rename"
            and str(Arguments[0]) == str(ChildPath)
            and FilePath(str(Arguments[1])).parent.name == ".kit-backup"
        ):
            assert not TargetPath.exists()
            raise PermissionError("controlled companion backup failure")

    AddAuditHook(DenyBackup)
    try:
        with Pytest.raises(
            PermissionError, match="controlled companion backup failure"
        ):
            _ = RegistryData.write(
                BuildSource(),
                TargetPath,
                format_id="format.bundle",
                options=WriteOptions(overwrite=True),
            )
    finally:
        IsActive = False
    assert TargetPath.read_bytes() == b"original parent"
    assert ChildPath.read_bytes() == b"original child"
    assert set(TmpPath.iterdir()) == {TargetPath, ChildPath}
