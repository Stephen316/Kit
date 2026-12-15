import json as JsonCodec
import subprocess as Subprocess
import sys as System
import tempfile as TempFiles
from hashlib import sha256 as ShaDigest
from pathlib import Path as FilePath


# real command refusals must protect the local provider before any vendor tool starts
def CheckLoaderGate() -> None:
    Script = (
        FilePath(__file__).resolve().parents[3]
        / "re/automation/LoaderEvidence/Query.py"
    )
    with TempFiles.TemporaryDirectory() as TempName:
        StorePath = FilePath(TempName)
        BindingPath = StorePath / "Binding.json"
        _ = BindingPath.write_text('{"schema":0}', encoding="utf-8")
        BindingHash = ShaDigest(BindingPath.read_bytes()).hexdigest()
        Variants = (
            (str(BindingPath), "0" * 64, "read-object"),
            (str(BindingPath), BindingHash, "read-object"),
            (
                str(StorePath / ".." / StorePath.name / "Binding.json"),
                BindingHash,
                "read-object",
            ),
            (str(BindingPath), BindingHash, "../shell"),
        )
        for BindName, BindHash, QueryName in Variants:
            Outcome = Subprocess.run(
                [
                    System.executable,
                    str(Script),
                    "--binding",
                    BindName,
                    "--binding-sha256",
                    BindHash,
                    "--query",
                    QueryName,
                ],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            assert Outcome.returncode == 2
            if QueryName != "../shell":
                assert JsonCodec.loads(Outcome.stdout)["status"] == "refused"
                assert str(StorePath) not in Outcome.stdout
            assert sorted(Entry.name for Entry in StorePath.iterdir()) == [
                "Binding.json"
            ]
