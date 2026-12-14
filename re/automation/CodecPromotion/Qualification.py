# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import re
from contextlib import contextmanager
from time import monotonic
from pathlib import Path
import subprocess
from threading import Thread, Timer
from uuid import uuid4

from CodecPromotion.Contract import matches


@contextmanager
def source_image(tree, reference, image, deadline):
    owner = "kit-codec-source-" + uuid4().hex
    staged = None
    created = False

    def command(*arguments):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise ValueError("qualification exhausted its source preparation deadline")
        try:
            return subprocess.check_output(["docker", *arguments], stderr=subprocess.PIPE, timeout=remaining).decode().strip()
        except subprocess.CalledProcessError as error:
            raise ValueError("qualification source " + arguments[0] + " failed: " + error.stderr.decode("utf-8", errors="replace")[-1536:]) from error

    try:
        command("create", "--pull=never", "--name", owner, image)
        created = True
        command("cp", str(tree), owner + ":/kit")
        command("cp", str(reference), owner + ":/reference")
        staged = command("commit", "--change", "LABEL org.tryunicad.kit.codec-source=" + owner, owner)
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", staged):
            raise ValueError("qualification source image lacks an exact local identity")
        yield staged
    finally:
        if created:
            subprocess.run(["docker", "rm", owner], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        if staged is not None and re.fullmatch(r"sha256:[0-9a-f]{64}", staged):
            subprocess.run(["docker", "image", "rm", "--no-prune", staged], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)


def observe(tree, sample, contract, case, image, reference):
    deadline = monotonic() + 120
    with source_image(tree, reference, image, deadline) as staged:
        return observe_image(sample, contract, case, staged, deadline)


def observe_image(sample, contract, case, image, deadline):
    name = "kit-codec-" + uuid4().hex
    probe = Path(__file__).with_name("Probe.py").resolve()
    source = "/input" + sample.suffix
    argv = [
        "docker", "run", "--rm", "--pull=never", "--name", name, "--network=none",
        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--user=65534:65534", "--pids-limit=64", "--memory=1g", "--cpus=1",
        "--log-driver=none", "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=256m,mode=1777",
        "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONPATH=/kit/src:/kit/Cli", "--env", "KIT_CODEC_CANDIDATE_ROOT=/kit",
        "--env", "KIT_CODEC_REFERENCE=/reference",
        "--volume", f"{sample}:{source}:ro",
        "--volume", f"{probe}:/probe.py:ro", "--entrypoint", "python", image,
        "/probe.py", source, contract["mode"], contract["target_suffix"], json.dumps(list(case["expect"])), contract.get("writer_stage", "public"),
    ]
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        diagnostic = bytearray()

        def drain_errors():
            while True:
                chunk = process.stderr.read(4096)
                if not chunk:
                    return
                diagnostic.extend(chunk[:max(0, 8192 - len(diagnostic))])

        reader = Thread(target=drain_errors, daemon=True)
        reader.start()
        remaining = deadline - monotonic()
        if remaining <= 0:
            process.kill()
            raise ValueError("qualification exhausted its source preparation deadline")
        expired = []

        def expire():
            expired.append(True)
            process.kill()

        timer = Timer(remaining, expire)
        timer.start()
        try:
            output = process.stdout.read(65537)
            if len(output) > 65536:
                raise ValueError("qualification response exceeds 64 KiB")
            status = process.wait(timeout=max(1, deadline - monotonic()))
            if status:
                reader.join(timeout=1)
                reason = "deadline exceeded" if expired else "exit " + str(status)
                raise ValueError("qualification container failed " + reason + ": " + diagnostic.decode("utf-8", errors="replace")[-1536:])
        finally:
            timer.cancel()
            process.kill()
            subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            reader.join(timeout=1)
    return matches(json.loads(output), case["expect"].values())


def run_probe(tree, sample, image, reference, probe, arguments, limit):
    name = "kit-codec-" + uuid4().hex
    source = "/input" + sample.suffix
    argv = [
        "docker", "run", "--rm", "--pull=never", "--name", name, "--network=none",
        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--user=65534:65534", "--pids-limit=64", "--memory=1g", "--cpus=1",
        "--log-driver=none", "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=256m,mode=1777",
        "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONPATH=/kit/src:/kit/Cli",
        "--volume", f"{reference}:/reference:ro", "--env", "KIT_CODEC_REFERENCE=/reference",
        "--volume", f"{tree}:/kit:ro", "--volume", f"{sample}:{source}:ro",
        "--volume", f"{probe}:/probe.py:ro", "--entrypoint", "python", image,
        "/probe.py", source, *arguments,
    ]
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        timer = Timer(120, process.kill)
        timer.start()
        try:
            output = process.stdout.read(limit + 1)
            if len(output) > limit:
                raise ValueError("qualification response exceeds its byte limit")
            if process.wait(timeout=120):
                raise ValueError("qualification container failed")
        finally:
            timer.cancel()
            process.kill()
            subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    return output
