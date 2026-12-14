import json

from InferenceGrid.Authoring.NativeReport import ParseNativeReport
from InferenceInputs import parse_metadata


def CheckReports(parser=ParseNativeReport):
    checks = 0
    case = {"measurements": list(range(25000))}
    report = {"cases": [case] * 16}
    raw = json.dumps(report).encode()
    try:
        parse_metadata(raw)
    except ValueError:
        checks += 1
    else:
        raise AssertionError("regression fixture must exceed the shared metadata limit")
    if parser(raw) != report or parser(json.dumps(case).encode()) != case:
        raise AssertionError("batch or single case observations changed")
    checks += 2
    deep = {"value": 0}
    for _ in range(64):
        deep = {"nested": deep}
    rejected = [
        b'{"cases":[],"cases":[]}',
        b'{"cases":[{"value":NaN}]}',
        b'{"cases":[{"value":Infinity}]}',
        b'{"cases":[{"value":1,"value":2}]}',
        b'{"cases":{}}', b'{"cases":[]}', b'{"cases":[1]}', b'[]',
        json.dumps({"cases": [{"values": [0] * 200000}]}).encode(),
        json.dumps({"cases": [deep]}).encode(),
        json.dumps({"header": [0] * 200000, "cases": [case]}).encode(),
        b'{' + b' ' * (16 * 1024 * 1024) + b'}',
    ]
    for raw in rejected:
        try:
            parser(raw)
        except (ValueError, RecursionError):
            checks += 1
        else:
            raise AssertionError("native report guard accepted an invalid input")
    return checks


if __name__ == "__main__":
    print(json.dumps({"status": "passed", "checks": CheckReports()}))
