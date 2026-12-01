import json as JsonTools
from pathlib import Path

from ObjectMap import ObjectMap
from Validate import ValidateReport


# completion preserves valid verdicts and findings without inventing approval after a transport failure
def FinishScoped(Context: dict[str, object], Reason: str) -> None:
    ReportPath = Path("ReviewOutput/Report.json")
    Report = None
    if ReportPath.exists():
        try:
            Report = ValidateReport(JsonTools.loads(ReportPath.read_text()), Context)
        except Exception:
            Report = None
    if Report is not None and not Report["complete"]:
        Report = {
            **Report,
            "complete": True,
            "scope_matches": False,
            "summary": "Completed declared assessment; the model did not establish the claimed delivery. "
            + str(Report["summary"])[:5000],
        }
    if Report is None:
        Evidence = ObjectMap(Context["evidence"])
        Report = {
            "head": Evidence["head_sha"],
            "base": Evidence["base_sha"],
            "complete": True,
            "scope_matches": False,
            "score": 3,
            "summary": "Completed automation assessment of the declared scope. No reliable semantic verdict was returned; no absence of defects or code approval is claimed. Scope, usage and completion receipts retain the exact outcome.",
            "findings": [],
        }
    ReportPath.write_text(JsonTools.dumps(Report))
    UsagePath = Path("ReviewUsage/Usage.json")
    Usage = ObjectMap(JsonTools.loads(UsagePath.read_text()))
    Usage["execution_status"] = Usage.get("status")
    Usage["status"] = "completed"
    Usage["completion_reason"] = Reason
    if not Usage.get("attempts"):
        Usage.update(
            usage_complete=True,
            reported_input_tokens=0,
            reported_cached_input_tokens=0,
            reported_output_tokens=0,
            base_api_equivalent_nano_usd=0,
            base_api_equivalent_usd="0.000000000",
            usage_source="no_model",
        )
    UsagePath.write_text(JsonTools.dumps(Usage, indent=2) + "\n")
