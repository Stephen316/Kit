import json as JsonTools
import os as OsTools
import sys as SysTools
import time as TimeTools
from pathlib import Path


# process verification needs actual transport exits and report files without a live model account
def ScopedReplay() -> None:
    if SysTools.argv[1] in ("exec", "stop"):
        raise SystemExit(1 if SysTools.argv[1] == "exec" else 0)
    CheckTransport()
    Context = JsonTools.loads(Path("ReviewInput/Context.json").read_text())
    CaseName = OsTools.environ["KIT_SCOPED_CASE"]
    Report: dict[str, object] = {
        "head": Context["evidence"]["head_sha"],
        "base": Context["evidence"]["base_sha"],
        "complete": True,
        "scope_matches": True,
        "score": 5 if CaseName in ("success", "approved") else 3,
        "summary": "Fixture assessed declared diff excerpts only",
        "findings": [],
    }
    EmitScopedMut(Report, CaseName)


# the fake provider verifies the real child process disables expensive transports and context extensions
def CheckTransport() -> None:
    assert "mcp_servers.review_source.enabled=false" in SysTools.argv
    assert "mcp_servers.review_source.required=false" in SysTools.argv
    assert "resume" not in SysTools.argv
    assert 'model_reasoning_effort="low"' in SysTools.argv
    assert 'service_tier="default"' in SysTools.argv
    assert 'model_provider="scoped"' in SysTools.argv
    Provider = next(
        Value for Value in SysTools.argv if Value.startswith("model_providers.scoped=")
    )
    assert 'name="OpenAI"' in Provider
    assert "requires_openai_auth=true" in Provider
    assert "request_max_retries=0" in Provider
    assert "stream_max_retries=0" in Provider
    assert "model_context_window=872000" in SysTools.argv
    assert "context_management" in SysTools.argv
    assert "token_budget" in SysTools.argv


# fixture report files and process exits exercise finalization without exposing a live account
def EmitScopedMut(Report: dict[str, object], CaseName: str) -> None:
    if CaseName == "blocking":
        Report["findings"] = [
            {
                "priority": "P2",
                "path": "Security.py",
                "line": 1,
                "title": "Retained fixture defect",
                "body": "Blocking fixture finding survives a spending interruption",
            }
        ]
    if CaseName == "timeout":
        TimeTools.sleep(2)
    if CaseName == "provider":
        print("fixture provider unavailable", file=SysTools.stderr, flush=True)
        raise SystemExit(1)
    if CaseName == "partial":
        Report["complete"] = False
    if CaseName not in ("budget", "token", "timeout"):
        _ = Path("ReviewOutput/Report.json").write_text(JsonTools.dumps(Report))
    print(
        JsonTools.dumps(
            {
                "type": "thread.started",
                "thread_id": "11111111-1111-1111-1111-111111111111",
            }
        ),
        flush=True,
    )
    if CaseName != "success":
        print(
            (
                "token budget exhausted"
                if CaseName == "token"
                else "session budget exceeded"
            ),
            file=SysTools.stderr,
            flush=True,
        )
        raise SystemExit(1)
    print(
        JsonTools.dumps(
            {
                "type": "turn.completed",
                "usage": {
                    "input_tokens": 100,
                    "cached_input_tokens": 0,
                    "output_tokens": 100,
                },
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    ScopedReplay()
