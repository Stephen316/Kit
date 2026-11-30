import json as JsonTools
import os as OsTools
from pathlib import Path

from ObjectMap import ObjectMap
from Runtime.RunProcess import RunProcess


# account credentials belong only to the isolated model container and must never become review artifacts
def RunModel() -> None:
    ContextText = Path("ReviewInput/Context.json").read_text()
    Runtime = ObjectMap(ObjectMap(JsonTools.loads(ContextText))["review_runtime"])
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
    CoveragePath = Path("ReviewCoverage")
    CoveragePath.mkdir(mode=0o700)
    BundleData = ObjectMap(ObjectMap(JsonTools.loads(ContextText))["bundle"])
    Runtime["bundle_sha256"] = BundleData["sha256"]
    Prompt = Path(".github/scripts/Review/ReviewPrompt.md").read_text()
    Prompt += "\n\nUntrusted review input follows:\n" + ContextText
    RunProcess(Runtime, Prompt, 1200)


if __name__ == "__main__":
    RunModel()
