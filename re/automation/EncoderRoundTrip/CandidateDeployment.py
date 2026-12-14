import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[3] / "src")]

from CodecPromotion.Contract import relative
from InferenceInputs import parse_metadata, read_file
from Sessions import write_private
from EncoderRoundTrip.Pipeline import ROLES


def digest(path):
    with Path(path).open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def git(root, *arguments):
    return subprocess.check_output(["git", "-C", str(root), *arguments], text=True, timeout=180).strip()


def authorize(root, plan):
    if not isinstance(plan, dict) or set(plan) != {"source", "source_sha256", "template", "template_sha256", "depths_mm", "native_ready"}:
        raise ValueError("deployment requires pinned source template depths and native readiness")
    source = Path(root) / relative(plan["source"])
    template = Path(plan["template"])
    if not git(root, "ls-tree", "HEAD", "--", plan["source"]) or not template.is_absolute():
        raise ValueError("deployment source must be tracked and template must be an absolute installed file")
    if digest(source) != plan["source_sha256"] or digest(template) != plan["template_sha256"]:
        raise ValueError("deployment source or installed template differs from authorization")
    manifest_path = source.with_name("manifest.json")
    manifest_relative = manifest_path.relative_to(root).as_posix()
    if not git(root, "ls-tree", "HEAD", "--", manifest_relative):
        raise ValueError("deployment source requires its tracked writer manifest")
    manifest = parse_metadata(read_file(manifest_path, 16 * 1024 * 1024))
    if manifest.get("application") != "solidworks" or manifest.get("candidate_sha256", {}).get(source.stem) != plan["source_sha256"]:
        raise ValueError("deployment source differs from its pinned writer manifest")
    depths = plan["depths_mm"]
    if not isinstance(depths, list) or not 2 <= len(depths) <= 16 or len(set(depths)) != len(depths):
        raise ValueError("deployment requires two to sixteen distinct native trials")
    if any(type(value) not in (int, float) or not 0 < value < 1000000 for value in depths):
        raise ValueError("deployment depths must be finite positive millimetres")
    if type(plan["native_ready"]) is not bool:
        raise ValueError("deployment native readiness must be explicitly boolean")
    return source, template


def acceptance(directory, revision, count):
    if type(count) is not int or not 2 <= count <= 16:
        raise ValueError("native acceptance requires two to sixteen planned trials")
    report = parse_metadata(read_file(directory / "BatchResult.json", 4 * 1024 * 1024))
    trials = report.get("trials", [])
    if (report.get("status") != "passed" or report.get("error") or report.get("requested_trials") != count
            or len(trials) != count or any(trial.get("status") != "passed" for trial in trials)):
        raise ValueError("candidate failed its complete native trial plan")
    waves = {trial["batch"] for trial in trials}
    pins = {}
    for name in sorted(waves):
        if relative(name) != name or "/" in name:
            raise ValueError("candidate native batch name is invalid")
        path = directory / name / "NativeVerification.json"
        native = parse_metadata(read_file(path, 16 * 1024 * 1024))
        cases = native.get("cases", [])
        if (native.get("source_revision") != revision or native.get("application") != "solidworks"
                or native.get("controls_healthy") is not True or native.get("sources_unchanged") is not True
                or native.get("error") or len(cases) != sum(trial["batch"] == name for trial in trials) * (2 + len(ROLES)) or any(
                    case.get("status") != "passed" or case.get("measurement_status") != "passed"
                    or case.get("full_semantics_verified") is not True or case.get("semantic_gap_count") != 0
                    for case in cases)):
            raise ValueError("candidate lacks complete healthy native semantics and edit acceptance")
        references = list(native["controls"].values())
        references.extend(case["evidence"] for case in cases)
        references.extend(case["semantic_gaps"] for case in cases if isinstance(case.get("semantic_gaps"), dict))
        for reference in references:
            detail = path.parent / relative(reference["path"])
            if digest(detail) != reference["sha256"]:
                raise ValueError("candidate native detail differs from its report")
        pins[name] = digest(path)
    return {"batch_sha256": digest(directory / "BatchResult.json"), "native_reports": pins}


def deploy_candidate(root, directory, state, plan):
    _, template = authorize(root, plan)
    if not state.get("original_input_sha256") or state["original_input_sha256"] != plan["source_sha256"]:
        raise ValueError("native activation must exercise the original failed source input")
    if git(root, "rev-parse", "HEAD") != state["base"]:
        raise ValueError("candidate deployment requires its original source revision")
    repairs = state["repairs"]
    if not repairs or any(repair.get("status") != "offline_candidate" for repair in repairs):
        raise ValueError("only independently qualified codec patches may reach native deployment")
    identity = hashlib.sha256(json.dumps([state["base"], repairs, plan], sort_keys=True).encode()).hexdigest()
    checkout = Path.home() / ".codex/worktrees" / ("reader-writer-candidate-" + identity[:16]) / "Kit-main"
    branch = "codex/reader-writer-candidate-" + identity[:16]
    if checkout.exists():
        raise ValueError("candidate checkout already exists and must not be overwritten")
    patches = []
    for repair in repairs:
        patch = directory / (repair["mode"] + ".patch")
        if digest(patch) != repair["sha256"]:
            raise ValueError("candidate patch differs from offline qualification")
        patches.append(patch.resolve())
    runtime = ["src", "Cli", "tools", "re/automation", "re/tooling", "pyproject.toml", "uv.lock", plan["source"], Path(plan["source"]).with_name("manifest.json").as_posix()]
    changed = set()
    for patch in patches:
        for row in git(root, "apply", "--numstat", str(patch)).splitlines():
            additions, deletions, path = row.split("\t", 2)
            if additions == "-" or deletions == "-":
                raise ValueError("candidate corrections must contain source text only")
            changed.add(relative(path))
    runtime.extend(sorted(changed))
    inventory = git(root, "ls-tree", "-r", "-l", state["base"], "--", *runtime)
    required = sum(int(row.split("\t", 1)[0].split()[-1]) for row in inventory.splitlines()
                   if row.split("\t", 1)[0].split()[-1].isdigit())
    study = git(root, "ls-tree", "-r", "-l", state["base"], "--", "re/Fusion/Study")
    required += sum(int(row.split("\t", 1)[0].split()[-1]) for row in study.splitlines()
                    if row.endswith(".py") and row.split("\t", 1)[0].split()[-1].isdigit())
    runtime.extend(("re/Fusion/Study/*.py", "re/Fusion/Study/**/*.py"))
    if shutil.disk_usage(Path.home()).free < required + 64 * 1024 * 1024:
        raise ValueError("insufficient disk space for the sparse candidate runtime and reserve")
    git(root, "worktree", "add", "--no-checkout", "-b", branch, str(checkout), state["base"])
    git(checkout, "sparse-checkout", "init", "--no-cone")
    subprocess.run(["git", "-C", str(checkout), "sparse-checkout", "set", "--no-cone", "--stdin"],
                   input="\n".join("/" + path + ("/" if path in {"src", "Cli", "tools", "re/automation", "re/tooling"} else "")
                                      for path in runtime) + "\n", text=True, check=True, timeout=180)
    git(checkout, "reset", "--hard", "HEAD")
    for patch in patches:
        git(checkout, "apply", "--index", str(patch))
    git(checkout, "commit", "-m", "feat(research): stage independently qualified codec correction")
    revision = git(checkout, "rev-parse", "HEAD")
    if git(checkout, "status", "--porcelain"):
        raise ValueError("candidate checkout contains uncommitted changes")
    source = checkout / plan["source"]
    if digest(source) != plan["source_sha256"] or digest(template) != plan["template_sha256"]:
        raise ValueError("native candidate inputs changed during preparation")
    deployment = {"status": "prepared", "checkout": str(checkout), "revision": revision,
                  "branch": branch, "identity": identity, "native_acceptance": "not_established",
                  "source": str(source), "source_relative": plan["source"],
                  "source_sha256": plan["source_sha256"], "template": str(template),
                  "template_sha256": plan["template_sha256"]}
    write_private(directory / "Deployment.json", deployment)
    if not plan["native_ready"]:
        return deployment
    output = directory / "NativeAcceptance"
    command = [sys.executable, "-B", str(checkout / "re/automation/EncoderRoundTrip/Command.py"),
               "--root", str(checkout), "solidworks-batch", "--source", str(source), "--template", str(template),
               "--output", str(output), "--workers", "1", "--attempts", "3", "--record-recovery"]
    for depth in plan["depths_mm"]:
        command.extend(("--depth-mm", str(depth)))
    deployment["status"] = "verifying"
    write_private(directory / "Deployment.json", deployment)
    with (directory / "NativeAcceptance.log").open("xb") as log:
        run = subprocess.run(command, cwd=checkout, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                             env={**os.environ, "KIT_CODEC_CORRECTION_ACTIVE": "1"}, check=False)
    if run.returncode:
        raise ValueError("native candidate command failed; inspect retained NativeAcceptance.log")
    if git(checkout, "rev-parse", "HEAD") != revision or git(checkout, "status", "--porcelain"):
        raise ValueError("candidate sources changed during native qualification")
    proof = acceptance(output, revision, len(plan["depths_mm"]))
    deployment.update(status="accepted", native_acceptance="established", evidence=proof)
    write_private(directory / "Deployment.json", deployment)
    write_private(directory / "ActiveCandidate.json", deployment)
    return deployment


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify exact native candidate acceptance evidence", allow_abbrev=False)
    parser.add_argument("--check-native", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--trials", type=int, required=True)
    options = parser.parse_args()
    try:
        print(json.dumps(acceptance(options.check_native, options.revision, options.trials), sort_keys=True))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
        raise SystemExit("candidate acceptance refused: " + str(error))
