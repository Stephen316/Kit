import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
from pathlib import Path

from ObjectMap import ObjectMap
from Runtime.RunProcess import RunProcess


# account credentials belong only to the isolated model container and must never become review artifacts
def RunModel() -> None:
    ContextText = Path("ReviewInput/Context.json").read_text()
    Runtime = ObjectMap(ObjectMap(JsonTools.loads(ContextText))["review_runtime"])
    Timeout = Runtime.get("execution_seconds", 300)
    if type(Timeout) is not int or not 1 <= Timeout <= 1800:
        raise ValueError("Invalid review execution deadline")
    BundleData = ObjectMap(ObjectMap(JsonTools.loads(ContextText))["bundle"])
    Runtime["bundle_sha256"] = BundleData["sha256"]
    ProcessTools.run(
        [
            "node",
            (
                ".github/scripts/Review/Bundle/Scoped/BuildScoped.cjs"
                if Runtime.get("review_mode") == "adaptive-diff"
                else ".github/scripts/Review/Bundle/BuildPrompt.cjs"
            ),
            str(BundleData["sha256"]),
        ],
        check=True,
        timeout=30,
    )
    AuthPath = Path("ReviewAuth")
    AuthPath.mkdir(mode=0o700)
    AuthFile = AuthPath / "auth.json"
    AuthFile.write_text(OsTools.environ["CODEX_AUTH_JSON"])
    AuthFile.chmod(0o600)
    AuthData = ObjectMap(JsonTools.loads(AuthFile.read_text()))
    if AuthData.get("auth_mode") != "chatgpt" or not ObjectMap(AuthData["tokens"]).get(
        "refresh_token"
    ):
        raise ValueError("CI needs a dedicated managed ChatGPT login")
    OutputPath = Path("ReviewOutput").resolve()
    OutputPath.mkdir()
    Runtime["budget_cents"] = int(OsTools.environ.get("REVIEW_BUDGET_CENTS", "25"))
    Prompt = Path("ReviewInput/Prompt.txt").read_text()
    RunProcess(Runtime, Prompt, Timeout)


if __name__ == "__main__":
    RunModel()
