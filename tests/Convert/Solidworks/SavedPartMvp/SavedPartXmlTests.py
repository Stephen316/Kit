from hashlib import sha256 as HashBytes
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExec

from pytest import mark as TestMark

from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from convert.adapters.solidworks.Container.Format import KFeaturesStream, KeywordsStream
from tests.Convert.Solidworks.SavedPartMvp.SavedPartMvpTests import KSourceFile

# a fresh sdk worker must reject hostile native xml before any publication occurs
KRefusalProgram = (
    "from pathlib import Path\n"
    "from sys import argv\n"
    "from convert.adapters.solidworks import ReencodeSavedPart\n"
    "source, target = map(Path, argv[1:])\n"
    "original = source.read_bytes()\n"
    "try:\n"
    "    ReencodeSavedPart(source, target)\n"
    "except ValueError:\n"
    "    assert not target.exists() and source.read_bytes() == original\n"
    "else:\n"
    "    raise AssertionError('unsafe XML was published')\n"
)


# a valid repacked control proves that hostile index refusals are not envelope construction failures
def TestXmlEnvelope(TmpPath: FilePath) -> None:
    Archive = SldprtArchive.from_bytes(KSourceFile.read_bytes())
    Source = TmpPath / "Control.sldprt"
    Target = TmpPath / "Reencoded.sldprt"
    Original = BuildSldprt(
        Archive.streams, FileId=Archive.file_id, FormatVersion=Archive.format_version
    )
    _ = Source.write_bytes(Original)
    Result = RunProcess(
        (
            PythonExec,
            "-B",
            "-c",
            (
                "from pathlib import Path\n"
                "from sys import argv\n"
                "from convert import open_document\n"
                "from convert.adapters.solidworks import ReencodeSavedPart\n"
                "source, target = map(Path, argv[1:])\n"
                "print(ReencodeSavedPart(source, target))\n"
                "assert open_document(target, strict=True).brep is not None\n"
            ),
            str(Source),
            str(Target),
        ),
        cwd=TmpPath,
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
    assert Result.stdout.strip() == HashBytes(Target.read_bytes()).hexdigest()
    assert Source.read_bytes() == Original


# real native archives must retain their source and refuse unsafe feature and keyword indices
@TestMark.parametrize("Member", (KFeaturesStream, KeywordsStream))
@TestMark.parametrize(
    "XmlValue",
    (
        b'<!DOCTYPE root [<!ENTITY value "expanded">]><root>&value;</root>',
        b'<!DOCTYPE root SYSTEM "file:///KitMustNotRead"><root/>',
        b"<root>&missing;</root>",
        b"<root>" + b"x" * (1024 * 1024) + b"</root>",
    ),
    ids=("entity", "external", "malformed", "oversized"),
)
def TestSavedXml(TmpPath: FilePath, Member: str, XmlValue: bytes) -> None:
    Archive = SldprtArchive.from_bytes(KSourceFile.read_bytes())
    Source = TmpPath / "Unsafe.sldprt"
    Target = TmpPath / "Refused.sldprt"
    Payload = b"\x86" + XmlValue if Member == KeywordsStream else XmlValue
    Original = BuildSldprt(
        {**Archive.streams, Member: Payload},
        FileId=Archive.file_id,
        FormatVersion=Archive.format_version,
    )
    _ = Source.write_bytes(Original)
    Result = RunProcess(
        (PythonExec, "-B", "-c", KRefusalProgram, str(Source), str(Target)),
        cwd=TmpPath,
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
    assert Source.read_bytes() == Original and not Target.exists()
    assert set(TmpPath.iterdir()) == {Source}
