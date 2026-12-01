from pathlib import Path

# the workflow builds and runs the review image under this one local tag
KImageName = "kit-review-runtime"

# the readonly container needs one private writable home instead of a shared system temporary path
KScratchPath = "/run/kit-review"


# production runs and the container smoke must share one isolation boundary rather than drifting copies
def DockerFlags(
    AuthPath: Path, OutputPath: Path, SchemaPath: Path, UserId: str
) -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "--read-only",
        "--user",
        UserId,
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=128",
        "--memory=4g",
        "--cpus=2",
        "--tmpfs",
        f"{KScratchPath}:rw,noexec,nosuid,size=256m,mode=0700,uid={UserId.split(':')[0]},gid={UserId.split(':')[1]}",
        "--interactive",
        "--mount",
        f"type=bind,src={AuthPath},dst=/auth",
        "--mount",
        f"type=bind,src={OutputPath},dst=/output",
        "--mount",
        f"type=bind,src={SchemaPath},dst=/schema/ReviewSchema.json,readonly",
        "--env",
        "CODEX_HOME=/auth",
        "--env",
        f"HOME={KScratchPath}",
        "--env",
        f"TMPDIR={KScratchPath}",
        "--workdir",
        KScratchPath,
    ]
