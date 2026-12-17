import hashlib
import subprocess


def git(root, *args):
    return subprocess.check_output(
        ["git", "-c", "safe.directory=" + str(root), "-C", str(root), *args],
        stderr=subprocess.DEVNULL,
    )


def source_identity(root, revision):
    if len(revision) != 40 or any(char not in "0123456789abcdef" for char in revision):
        raise ValueError("full revision required")
    if git(root, "rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("decoder revision mismatch")
    git(root, "diff", "--exit-code", revision, "--", "src")
    untracked = git(root, "ls-files", "--others", "src").decode().splitlines()
    if any(path.endswith((".py", ".pyd", ".so")) for path in untracked):
        raise ValueError("untracked decoder source")
    paths = git(root, "ls-tree", "-r", "--name-only", revision, "src").decode().splitlines()
    digest = hashlib.sha256()
    for path in paths:
        target = root / path
        if target.is_symlink() or not target.resolve().is_relative_to(root):
            raise ValueError("decoder source escapes root")
        content = target.read_bytes()
        digest.update(path.encode() + b"\0" + hashlib.sha256(content).digest())
    return {"revision": revision, "working_source_sha256": digest.hexdigest()}
