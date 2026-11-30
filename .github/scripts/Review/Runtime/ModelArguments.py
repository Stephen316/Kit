import os as OsTools
import re as RegexTools
from pathlib import Path

from Security.CheckModel import CheckModel


# account execution permits only fixed isolation flags and constrained model configuration
def ModelArguments(Runtime: dict[str, object]) -> list[str]:
    BudgetCents = int(str(Runtime.get("budget_cents", 25)))
    if not 1 <= BudgetCents <= 10000:
        raise ValueError("Invalid review budget")
    BudgetUnits = int(str(Runtime.get("budget_units", BudgetCents * 10000)))
    if not 1 <= BudgetUnits <= BudgetCents * 10000:
        raise ValueError("Invalid remaining review budget")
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
    if Runtime["model"] != "gpt-6.1-terra":
        raise ValueError(
            "Configured review model is absent from the pinned direct catalog"
        )
    BundleHash = str(Runtime.get("bundle_sha256", ""))
    if not RegexTools.fullmatch(r"[a-f0-9]{64}", BundleHash):
        raise ValueError("Review requires an immutable source bundle")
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
        f"type=bind,src={Path('ReviewInput/Bundle').resolve()},dst=/sources,readonly",
        "--mount",
        f"type=bind,src={Path('ReviewCoverage').resolve()},dst=/coverage",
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
        "-c",
        "features.rollout_budget={enabled=true,enforce_limit=true,limit_tokens="
        + str(BudgetUnits)
        + ",sampling_token_weight=5.0,prefill_token_weight=1.0,reminder_at_context_start=true,reminder_at_remaining_tokens=["
        + (str(BudgetUnits // 5) if BudgetUnits > 5 else "")
        + "]}",
        "-c",
        'mcp_servers.review_source.command="node"',
        "-c",
        'mcp_servers.review_source.args=["/opt/kit-review/Reader.cjs","/sources","/coverage/Reads.jsonl","'
        + BundleHash
        + '"]',
        "-c",
        "mcp_servers.review_source.required=true",
        "-c",
        'mcp_servers.review_source.enabled_tools=["inventory","read","search","references"]',
        "-c",
        "tool_output_token_limit=131072",
        "--ignore-user-config",
        "--ignore-rules",
        "--json",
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
        "code_mode",
        "--disable",
        "code_mode_host",
        "-c",
        'model_catalog_json="/opt/kit-review/Models.json"',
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
