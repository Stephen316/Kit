import json as JsonTools
import sys as SysTools
from typing import cast

from ObjectMap import ObjectMap
from Security.ResolveInput import ResolveInput
from Bundle.CheckCoverage import CheckCoverage
from Validation.CheckEnvelope import CheckEnvelope


# model output is untrusted and must not directly select a github approval action
def ValidateReport(Value: object, Context: dict[str, object]) -> dict[str, object]:
    Report = ObjectMap(Value)
    CheckEnvelope(Report, Context)
    Findings = Report["findings"]
    if not isinstance(Findings, list) or len(Findings) > 50:
        raise ValueError("Invalid findings inventory")
    Paths = {ObjectMap(Entry)["path"] for Entry in cast(list[object], Context["files"])}
    for Entry in cast(list[object], Findings):
        Finding = ObjectMap(Entry)
        if set(Finding) != {"priority", "path", "line", "title", "body"}:
            raise ValueError("Unexpected finding fields")
        if (
            Finding["priority"] not in ("P1", "P2", "P3")
            or Finding["path"] not in Paths
        ):
            raise ValueError("Invalid finding location or priority")
        if type(Finding["line"]) is not int or Finding["line"] < 1:
            raise ValueError("Invalid finding line")
        for Field in ("title", "body"):
            if (
                not isinstance(Finding[Field], str)
                or not 1 <= len(cast(str, Finding[Field])) <= 3000
            ):
                raise ValueError("Invalid finding text")
    if Report["complete"] and "bundle" in Context:
        CheckCoverage(Context)
    return Report


if __name__ == "__main__":
    ValidateReport(
        JsonTools.loads(ResolveInput(SysTools.argv[1]).read_text()),
        ObjectMap(JsonTools.loads(ResolveInput(SysTools.argv[2]).read_text())),
    )
