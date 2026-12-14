import hashlib
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from CodecPatch import git
from InferenceInputs import parse_metadata, read_file
from Sessions import write_private


BASE_IMAGE = "python@sha256:9aaa474097d094040649f2162a627c0049b408f52138d980916788d80f04802f"
RECIPE = "re/automation/CodecPromotion/Runtime.Dockerfile"
CACHE_LABEL = "org.tryunicad.kit.qualification-inputs"
LINUX_TARGETS = {
    "linux/x86_64": "x86_64-unknown-linux-gnu",
    "linux/amd64": "x86_64-unknown-linux-gnu",
    "linux/aarch64": "aarch64-unknown-linux-gnu",
    "linux/arm64": "aarch64-unknown-linux-gnu",
}


class ProvisionError(RuntimeError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def command(*args, cwd=None, timeout=30):
    return subprocess.check_output(args, cwd=cwd, timeout=timeout, stderr=subprocess.PIPE)


def inspect_image(ref, cache_key, platform):
    try:
        image_id, image_platform, label = command(
            "docker", "image", "inspect", "--format",
            '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "' + CACHE_LABEL + '"}}', ref,
        ).decode().strip().split()
    except (subprocess.CalledProcessError, ValueError):
        return None
    if image_platform == platform and label == cache_key and re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        return image_id
    return None


def provision(root, base, receipt_path):
    try:
        platform = command("docker", "info", "--format", "{{.OSType}}/{{.Architecture}}").decode().strip()
    except (OSError, UnicodeError, subprocess.SubprocessError) as error:
        raise ProvisionError("offline_runtime_unavailable", "Docker daemon is unavailable") from error
    if platform not in LINUX_TARGETS:
        raise ProvisionError("offline_runtime_unavailable", "qualification requires an amd64 or arm64 Linux Docker daemon")
    target = LINUX_TARGETS[platform]
    container_platform = "linux/amd64" if target.startswith("x86_64") else "linux/arm64"
    step = "read the pinned qualification inputs"
    try:
        files = {
            path: git(root, "cat-file", "blob", f"{base}:{path}", stdout=subprocess.PIPE, timeout=30).stdout
            for path in ("pyproject.toml", "uv.lock", RECIPE)
        }
        inputs = hashlib.sha256(f"v1:{BASE_IMAGE}:3.14:{target}".encode())
        for path, data in files.items():
            inputs.update(path.encode() + b":" + hashlib.sha256(data).digest())
        cache_key = inputs.hexdigest()
        step = "inspect the recorded qualification image"
        try:
            receipt = parse_metadata(read_file(receipt_path, 4096))
        except FileNotFoundError:
            receipt = {}
        pinned = receipt.get("image")
        if (receipt.get("inputs_sha256") == cache_key
                and isinstance(pinned, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", pinned)
                and inspect_image(pinned, cache_key, container_platform) == pinned):
            return pinned
        with TemporaryDirectory() as temporary:
            work = Path(temporary)
            for path, data in files.items():
                (work / Path(path).name).write_bytes(data)
            step = "export the locked dependencies"
            command("uv", "--no-config", "export", "--frozen", "--no-default-groups",
                    "--no-emit-project", "--output-file", "Runtime.txt", cwd=work, timeout=120)
            step = "install the hash-locked Linux wheels into the build context"
            command("uv", "--no-config", "pip", "install", "--no-build", "--require-hashes", "--no-deps",
                    "--python-version", "3.14", "--python-platform", target, "--target", "Runtime",
                    "--requirements", "Runtime.txt", cwd=work, timeout=300)
            step = "obtain the digest-pinned base image"
            try:
                base_platform = command("docker", "image", "inspect", "--format",
                                        "{{.Os}}/{{.Architecture}}", BASE_IMAGE).decode().strip()
            except subprocess.CalledProcessError:
                base_platform = None
            if base_platform != container_platform:
                command("docker", "pull", "--platform", container_platform, BASE_IMAGE, timeout=300)
            step = "build the qualification image offline"
            command("docker", "build", "--load", "--network=none", "--platform", container_platform,
                    "--build-arg", f"BaseImage={BASE_IMAGE}",
                    "--file", "Runtime.Dockerfile", "--label", f"{CACHE_LABEL}={cache_key}",
                    "--iidfile", "Image.id", "Runtime", cwd=work, timeout=300)
            step = "verify the built image identity"
            image_id = (work / "Image.id").read_text(encoding="ascii").strip()
            if (not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id)
                    or inspect_image(image_id, cache_key, container_platform) != image_id):
                raise ValueError("qualification image has no verified local identity")
            step = "record the qualification image identity"
            write_private(receipt_path, {"image": image_id, "inputs_sha256": cache_key})
            return image_id
    except (OSError, UnicodeError, ValueError, subprocess.SubprocessError) as error:
        raise ProvisionError("offline_runtime_provision_failed", f"could not {step}") from error
