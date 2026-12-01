# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

from NativeAcceptance.Availability import ApiStatus
from NativeAcceptance.Records import Endpoint, LockEndpoint, ReadJson


# first use installs the verifier and lets the application attest its own startup capability
def SetupFusion(root):
    if (
        sys.platform not in ("darwin", "win32")
        or ApiStatus("fusion")["status"] == "available"
    ):
        return
    from NativeAcceptance.ApiCommand import EnableFusion

    EnableFusion(root)
    configured = os.environ.get("KIT_FUSION_EXECUTABLE")
    if configured:
        candidates = [Path(configured)]
    elif sys.platform == "darwin":
        candidates = list(
            (
                Path.home()
                / "Library/Application Support/Autodesk/webdeploy/production"
            ).glob("*/Autodesk Fusion.app/Contents/MacOS/Autodesk Fusion")
        )
    else:
        base = os.environ.get("LOCALAPPDATA")
        candidates = (
            []
            if base is None
            else list(
                (Path(base) / "Autodesk/webdeploy/production").glob("*/Fusion360.exe")
            )
        )
    candidates = [path for path in candidates if path.is_absolute() and path.is_file()]
    if not candidates:
        return
    executable = max(candidates, key=lambda path: path.stat().st_mtime_ns)
    with LockEndpoint(Endpoint() / "bootstrap.lock"):
        if ApiStatus("fusion")["status"] == "available":
            return
        session = secrets.token_hex(24)
        process = subprocess.Popen(
            [str(executable)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=executable.parent,
            env={
                **os.environ,
                "KIT_NATIVE_VERIFY_SESSION": session,
                "KIT_NATIVE_VERIFY_BOOTSTRAP": "1",
            },
        )
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            try:
                ready = ReadJson(Endpoint() / "ready.json")
                if (
                    ready.get("pid") == process.pid
                    and ApiStatus("fusion")["status"] == "available"
                ):
                    process.wait(timeout=30)
                    return
            except FileNotFoundError:
                pass
            if process.poll() is not None:
                return
            time.sleep(0.25)
        print(
            "kit: Fusion verifier startup pending; complete installed application sign in and onboarding, then rerun",
            file=sys.stderr,
        )
