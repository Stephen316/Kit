# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess


def Prepare(source, output, runner):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != "a281a292b30b9a0033a1142661db7e98fa911280b4b94aa0868cf011c85e741e":
        raise ValueError("unrecognized default guard launcher")
    runner = runner.resolve(strict=True)
    relative = "re/automation/InferenceGrid/Authoring/RetainedCycle.py"
    revision = subprocess.check_output(["git", "-C", runner, "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "-C", runner, "status", "--porcelain", "--untracked-files=all", "--", "re/automation"]):
        raise ValueError("unclean cycle checkout")
    script = runner / relative
    expected = sha256(script.read_bytes()).hexdigest()
    prefix, launch = raw.decode().replace("\r\n", "\n").rsplit("runpy.run_path", 1)
    text = prefix + f"""
import hashlib,json,subprocess
config=guard/'RetainedCycle.json'
status=guard/'Status.json'
prior=json.loads(status.read_bytes()) if config.exists() and status.exists() else {{}}
offline_only=(prior.get('status')=='failed'
              and prior.get('reason')=='no eligible progress-qualified successor cohort'
              and prior.get('pending_capture_batches')==0)
if not offline_only:
    runpy.run_path{launch.rstrip()}
if config.exists() and not (guard/'Stop.json').exists():
    runner=pathlib.Path({str(runner)!r})
    script=runner/{relative!r}
    if (json.loads(config.read_bytes())['pins']['runner']!={revision!r}
            or hashlib.sha256(script.read_bytes()).hexdigest()!={expected!r}
            or subprocess.check_output(['git','-C',runner,'rev-parse','HEAD'],text=True).strip()!={revision!r}
            or subprocess.check_output(['git','-C',runner,'status','--porcelain','--untracked-files=all','--','re/automation'])):
        raise ValueError('reviewed cycle changed')
    subprocess.run([sys.executable,'-B',script,config],check=True,stdout=sys.stdout,stderr=sys.stderr)
"""
    compile(text, str(output), "exec")
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


if __name__ == "__main__":
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runner", type=Path, required=True)
    args = parser.parse_args()
    Prepare(args.source, args.output, args.runner)
