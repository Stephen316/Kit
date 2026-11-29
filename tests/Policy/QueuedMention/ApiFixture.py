import json as JsonTools
import sys as SysTools
from pathlib import Path


# recorded transport preserves actual polling decisions while refusing unregistered api requests
def MainRun() -> None:
    RouteName = SysTools.argv[2].split("?")[0]
    with Path("Calls.jsonl").open("a") as OutputFile:
        _ = OutputFile.write(JsonTools.dumps(RouteName) + "\n")
    Responses = JsonTools.loads(Path("Routes.json").read_text())
    if RouteName not in Responses:
        raise SystemExit(1)
    print(JsonTools.dumps(Responses[RouteName]))


if __name__ == "__main__":
    MainRun()
