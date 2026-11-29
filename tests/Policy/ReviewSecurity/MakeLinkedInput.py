import json as JsonTools
from pathlib import Path


# distinct parent reports reveal whether the production reader preserves symlink traversal semantics
def MakeLinkedInput(TempPath: Path, Report: dict[str, object]) -> Path:
    (TempPath / "Nested" / "Leaf").mkdir(parents=True)
    (TempPath / "Linked").symlink_to(
        TempPath / "Nested" / "Leaf", target_is_directory=True
    )
    _ = (TempPath / "Nested" / "Report.json").write_text(JsonTools.dumps(Report))
    _ = (TempPath / "Report.json").write_text("{}")
    return TempPath / "Linked" / ".." / "Report.json"
