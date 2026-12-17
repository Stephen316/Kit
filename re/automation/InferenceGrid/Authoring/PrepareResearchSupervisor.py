# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def Prepare(source, output, runner):
    raw = source.read_bytes()
    adaptive = sha256(raw).hexdigest() == "765ccebb89c85640251d95cff9e012d64c28e38686a5a9ee16c6010864698d26"
    resolving = sha256(raw).hexdigest() == "cb876231e94b6672093600bf4eb7b7f2f2473fded31e82a9dd918233383e5da7"
    if not resolving and not adaptive and sha256(raw).hexdigest() != "c5e8a7e72949b73ff4572dd21c5edfa08838a2174deed2496cdecf316c42914a":
        raise ValueError("unexpected field cycle launcher")
    runner = runner.resolve(strict=True)
    config = source.parent / ("DefaultResearch.json" if adaptive else "ResearchSupervisor.json")
    if resolving:
        config = source.parent / "CompletionSupervisor.json"
    settings = json.loads(config.read_bytes())
    revision = settings["revision"]
    relative = "re/automation/InferenceGrid/Authoring/SuperviseResearch.py"
    if (subprocess.check_output(["git", "-C", runner, "rev-parse", "HEAD"], text=True).strip() != revision
            or subprocess.check_output(["git", "-C", runner, "status", "--porcelain", "--untracked-files=all"])):
        raise ValueError("unexpected supervisor checkout")
    expected = sha256((runner / relative).read_bytes()).hexdigest()
    pin = sha256(config.read_bytes()).hexdigest()
    prefix = raw.decode().split("if config.exists() and not (guard/'Stop.json').exists():")[0]
    text = prefix + f"""if config.exists() and not (guard/'Stop.json').exists():
    runner=pathlib.Path({str(runner)!r})
    script=runner/{relative!r}
    settings=guard/{config.name!r}
    if (hashlib.sha256(settings.read_bytes()).hexdigest()!={pin!r}
            or hashlib.sha256(script.read_bytes()).hexdigest()!={expected!r}
            or subprocess.check_output(['git','-C',runner,'rev-parse','HEAD'],text=True).strip()!={revision!r}
            or subprocess.check_output(['git','-C',runner,'status','--porcelain','--untracked-files=all'])):
        raise ValueError('supervisor changed')
    subprocess.run([sys.executable,'-B',script,settings],cwd=runner,check=True,stdout=sys.stdout,stderr=sys.stderr)
"""
    compile(text, str(output), "exec")
    with output.open("xb") as target:
        target.write(text.encode())


if __name__ == "__main__":
    Prepare(*(Path(arg) for arg in sys.argv[1:]))
