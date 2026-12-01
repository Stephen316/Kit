# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import dumps as DumpJson, loads as LoadJson
from os import environ as KEnvironment, name as KSystemName, pathsep as KPathSeparator
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from pytest import mark as TestMark


# remote evidence errors must fail across the process boundary without a vendor installation
@TestMark.parametrize("ModeValue", ("unavailable", "badpath", "badhash", "revision"))
def CheckTransport(TmpPath: FilePath, ModeValue: str) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    ToolsPath = TmpPath / "Tools"
    ToolsPath.mkdir()
    Fixture = FilePath(__file__).with_name("SshReply.py")
    if KSystemName == "nt":
        _ = (ToolsPath / "SshReply.py").write_bytes(Fixture.read_bytes())
        _ = (ToolsPath / "ssh.cmd").write_text(
            f'@"{KPythonPath}" "%~dp0SshReply.py" %*\n', encoding="utf-8"
        )
    else:
        SshPath = ToolsPath / "ssh"
        _ = SshPath.write_text(
            "#!" + KPythonPath + "\n" + Fixture.read_text(), encoding="utf-8"
        )
        SshPath.chmod(0o700)
    ConfigPath = TmpPath / ".kit/verification/Hosts.json"
    ConfigPath.parent.mkdir(parents=True)
    _ = ConfigPath.write_text(
        DumpJson(
            {
                "version": 1,
                "hosts": {
                    "solidworks": {
                        "host": "test-host",
                        "checkout": str(RootPath),
                        "python": "python",
                        "timeout_seconds": 30,
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    ConfigPath.chmod(0o600)
    OutputPath = TmpPath / "NativeVerification.json"
    Reply = RunProcess(
        (
            KPythonPath,
            str(FilePath(__file__).with_name("TransportEntry.py")),
            str(RootPath),
            str(OutputPath),
        ),
        env={
            **KEnvironment,
            "HOME": str(TmpPath),
            "USERPROFILE": str(TmpPath),
            "PATH": str(ToolsPath) + KPathSeparator + KEnvironment.get("PATH", ""),
            "KIT_REPLY_MODE": ModeValue,
        },
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert Reply.returncode == (0 if ModeValue == "unavailable" else 1), Reply.stderr
    if ModeValue != "unavailable":
        assert not OutputPath.exists()
        assert not (TmpPath / "escape.json").exists()
        return
    Report = LoadJson(OutputPath.read_bytes())
    assert Report["status"] == "api_unavailable"
    assert Report["full_semantics_verified"] is False
    assert Report["conversion_qualified"] is False
    assert (TmpPath / Report["controls"]["before"]["path"]).is_file()
    assert FilePath(Report["remote_report"]).is_file()
