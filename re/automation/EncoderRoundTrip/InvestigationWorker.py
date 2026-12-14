import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from EncoderRoundTrip.InvestigationPool import KIND, authority, profile
from InferenceInputs import read_input
from InferenceSession import read_session
from Investigator.Run import run
from Investigator.Runtime import RuntimeNotReady
from Investigator.Storage import digest, record


def main(manifest, pin, session):
    session = Path(session).resolve(strict=True)
    if str(session) != os.environ.get("KIT_SESSION"):
        raise ValueError("investigation worker requires its owned supervisor session")
    packet, _ = read_session(session)
    job = packet["job"]
    options = job["options"]
    if (job["kind"] != KIND or set(options) != {"question", "admission_sha256"}
            or options["admission_sha256"] != pin or job["id"] != "investigation:" + options["question"]):
        raise ValueError("investigation session differs from its admitted question")
    state = None
    try:
        value = authority(ROOT, manifest, pin)
        if job["tool_version"] != value["controller_revision"]:
            raise ValueError("investigation session code pin differs from authority")
        input_value = packet["inputs"]["profile"]
        raw = read_input(session, input_value, 1024 * 1024)
        destination = profile(value, raw, options["question"])
        if input_value["binding"] != "investigation-profile:" + digest(raw):
            raise ValueError("investigation input differs from its content binding")
        destination.mkdir(parents=True, mode=0o700, exist_ok=True)
        os.environ["CODEX_HOME"] = value["codex_home"]
        state = run(session / input_value["path"], ROOT)
    except (OSError, ValueError, TypeError, KeyError, RuntimeNotReady) as error:
        status = "blocked_" + type(error).__name__
    else:
        status = state["status"]
    outcome = "completed" if status in {"stopped", "repair_publication_attempted"} else "rejected"
    records = {"status": status, "question": options["question"],
               "completed_decisions": state.get("completed_decisions", 0) if state else 0}
    record(session / "result.json", {"outcome": outcome, "reason": "investigator " + status,
                                     "records": records})


if __name__ == "__main__":
    main(*sys.argv[1:])
