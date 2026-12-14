import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[3] / "src")]

from CodecPromotion.Evidence import evidence
from InferenceGrid.FeatureRoutes import FeatureRecipes
from Ledger import Ledger
from Pilot.PilotConfig import PilotConfig
from Sessions import write_private


def infer_failure(root, directory, scope, feature, failure):
    recipe = FeatureRecipes.get(feature)
    if recipe is None or recipe.Scope != scope or recipe.Experiment is not None:
        raise ValueError("failure has no reviewed offline inference route for its approved scope")
    if directory.resolve().is_relative_to(root.resolve()):
        raise ValueError("failure inference output must stay outside the source checkout")
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True, timeout=20).strip()
    trigger = failure.read_bytes()
    if json.loads(trigger).get("status") not in {"failed", "incomplete", "coverage_incomplete", "blocked"}:
        raise ValueError("deterministic inference requires an actual failed or unresolved research result")
    write_private(directory / "Trigger.json", {"failure_sha256": hashlib.sha256(trigger).hexdigest(),
                                              "failure_path": str(failure.resolve()), "feature": feature,
                                              "scope": scope, "source_revision": revision})
    store = directory / "Store"
    with Ledger(store, create=True, max_running=1):
        pass
    config, _, _ = PilotConfig(directory, root, 1)
    submitted = recipe.Submit(store, revision)
    write_private(directory / "Submission.json", submitted)
    command = [sys.executable, "-B", str(root / "re/automation/Supervisor.py"), "--config", str(config),
               "run", "--idle-seconds", "3", "--max-seconds", "1800"]
    with (directory / "Supervisor.log").open("xb") as log:
        result = subprocess.run(command, cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                check=False, timeout=1890)
    if result.returncode:
        raise ValueError("deterministic failure inference failed; inspect retained Supervisor.log")
    job = submitted["assessment_job"]
    with Ledger(store) as ledger:
        (row,) = ledger.status(job)["jobs"]
    if row["state"] != "completed" or not row.get("receipt"):
        raise ValueError("deterministic failure inference did not complete its assessment")
    try:
        finding, sources = evidence(store, job, row["receipt"])
    except ValueError as error:
        write_private(directory / "Result.json", {"status": "blocked", "store": str(store), "job": job,
                      "receipt": row["receipt"], "source_revision": revision, "scope": scope,
                      "failure_sha256": hashlib.sha256(trigger).hexdigest(), "reason": str(error),
                      "model_execution": False, "native_execution": False})
        raise
    if finding["scope"] != scope or failure.read_bytes() != trigger:
        raise ValueError("inference scope or triggering failure changed during execution")
    outcome = {"status": "completed", "store": str(store), "job": job, "receipt": row["receipt"],
               "source_revision": revision, "failure_sha256": hashlib.sha256(trigger).hexdigest(),
               "discovery_sources": sorted(sources), "scope": scope,
               "model_execution": False, "native_execution": False}
    write_private(directory / "Result.json", outcome)
    return outcome


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Route an actual research failure through reviewed deterministic inference", allow_abbrev=False)
    parser.add_argument("--failure", type=Path, required=True)
    parser.add_argument("--feature", required=True)
    parser.add_argument("--scope", required=True)
    parser.add_argument("--directory", type=Path, required=True)
    options = parser.parse_args()
    try:
        result = infer_failure(Path(__file__).resolve().parents[3], options.directory.resolve(),
                               options.scope, options.feature, options.failure.resolve(strict=True))
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError) as error:
        raise SystemExit("failure inference refused: " + str(error))
