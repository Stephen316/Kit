import os as OsTools
from pathlib import Path

from Security.CheckModel import CheckModel


# account execution permits only fixed isolation flags and constrained model configuration
def ModelArguments(Runtime: dict[str, object]) -> list[str]:
    EffortName = next(
        (
            Value
            for Value in ("minimal", "low", "medium", "high", "xhigh")
            if Value == Runtime["reasoning_effort"]
        ),
        None,
    )
    ServiceName = next(
        (
            Value
            for Value in ("priority", "flex", "default")
            if Value == Runtime["service_tier"]
        ),
        None,
    )
    if EffortName is None or ServiceName is None:
        raise ValueError("Invalid review runtime configuration")
    return [
        "docker",
        "run",
        "--rm",
        "--name",
        f"kit-review-{int(OsTools.environ['GITHUB_RUN_ID'])}-{int(OsTools.environ['GITHUB_RUN_ATTEMPT'])}",
        "--read-only",
        "--user",
        f"{OsTools.getuid()}:{OsTools.getgid()}",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=128",
        "--memory=4g",
        "--cpus=2",
        "--tmpfs",
        f"/run/kit-review:rw,noexec,nosuid,size=256m,mode=0700,uid={OsTools.getuid()},gid={OsTools.getgid()}",
        "--interactive",
        "--mount",
        f"type=bind,src={Path('ReviewAuth').resolve()},dst=/auth",
        "--mount",
        f"type=bind,src={Path('ReviewOutput').resolve()},dst=/output",
        "--mount",
        f"type=bind,src={Path('.github/scripts/Review/ReviewSchema.json').resolve()},dst=/schema/ReviewSchema.json,readonly",
        "--env",
        "CODEX_HOME=/auth",
        "--env",
        "HOME=/run/kit-review",
        "--env",
        "TMPDIR=/run/kit-review",
        "--workdir",
        "/run/kit-review",
        "kit-review-runtime",
        "codex",
        "exec",
        "--model",
        CheckModel(str(Runtime["model"])),
        "-c",
        f'model_reasoning_effort="{EffortName}"',
        "-c",
        f'service_tier="{ServiceName}"',
        "--ignore-user-config",
        "--ignore-rules",
        "--ephemeral",
        "--skip-git-repo-check",
        "--sandbox",
        "read-only",
        "--disable",
        "shell_tool",
        "--disable",
        "unified_exec",
        "--disable",
        "apps",
        "--disable",
        "plugins",
        "--disable",
        "browser_use",
        "--disable",
        "computer_use",
        "--disable",
        "code_mode_host",
        "--disable",
        "multi_agent",
        "--disable",
        "multi_agent_v2",
        "--disable",
        "view_image",
        "--disable",
        "image_generation",
        "--disable",
        "skill_search",
        "--disable",
        "tool_suggest",
        "--disable",
        "goals",
        "--disable",
        "artifact",
        "--disable",
        "sleep_tool",
        "--disable",
        "hooks",
        "-c",
        'web_search="disabled"',
        "-c",
        'cli_auth_credentials_store="file"',
        "--output-schema",
        "/schema/ReviewSchema.json",
        "--output-last-message",
        "/output/Report.json",
        "-",
    ]
