import json
import sys
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.CheckSweepSources import CheckSweepSources


def Verify(path):
    expected = {
        "feature": (True, True), "segment": (True, True),
        "idOnly": (False, True), "markedIdOnly": (False, True),
        "empty": (False, False), "multiple": (False, False),
        "missingCurve": (False, True), "wrongOwner": (True, False),
        "missing": (False, True), "mixed": (False, True),
        "absentMarks": (False, False),
    }
    for line in path.read_text(encoding="utf-8").splitlines():
        if line == "compiled":
            continue
        row = json.loads(line)
        name, reading = row["case"], row["reading"]
        verdicts = expected.pop(name)
        for role, allowed in zip(("profile", "path"), verdicts):
            check, = reading[role + "_checks"]
            if name == "absentMarks" and role == "profile" and check["definition_equalities"] != [[]]:
                raise ValueError("unmatched sweep definition credited by ID")
            if (check["identity_source"] != ("definition" if allowed else "unmatched")
                    or bool(reading[role + "_equalities"]) != allowed):
                raise ValueError(f"{name} collector {role} identity differs")
        try:
            CheckSweepSources(reading)
        except ValueError:
            if all(verdicts):
                raise
        else:
            if not all(verdicts):
                raise ValueError(f"{name} checker accepted contradictory sweep evidence")
    if expected:
        raise ValueError(f"missing sweep controls {sorted(expected)}")


if __name__ == "__main__":
    Verify(Path(sys.argv[1]))
    print("compatible")
