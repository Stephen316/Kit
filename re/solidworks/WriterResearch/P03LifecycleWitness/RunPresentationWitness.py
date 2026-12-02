"""Collect one exact P03 case. Native phases are reserved for the SOLIDWORKS owner."""

import argparse
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PresentationWitness import ROOT, digest, require, verify_collection, verify_packet, verify_phase
import RunSolidWorksBossWitness as boss

HERE = Path(__file__).resolve().parent.relative_to(ROOT)
EXTRA_SOURCES = tuple(HERE / name for name in (
    "RunPresentationWitness.py", "PresentationWitness.py", "PrepareSourceOrderWitness.py",
    "BossPresentationWitness.cs",
)) + tuple(HERE.parent / name for name in ("HeaderLogs.py", "HeaderSelf.py", "HeaderTail.py"))


def sources(revision):
    pins = boss.SourcePins(revision, ExtraSources=EXTRA_SOURCES)
    subprocess.run(
        [boss.windows_git(), "--no-replace-objects", "-C", str(ROOT), "diff", "--quiet",
         revision, "--", "src", "re/solidworks/WriterResearch"],
        check=True, timeout=30,
    )
    return pins


def phase(output, name, plan, plan_hash, input_hash, executable, timeout, previous=None):
    phase_dir = output / name
    phase_dir.mkdir(mode=0o700, exist_ok=False)
    edit = name == "edit"
    restored = output / "Restored.SLDPRT"
    archive = phase_dir / "Scratch.SLDPRT" if edit else restored
    if edit:
        boss.CopyEvidence(output / "Candidate.SLDPRT", archive, input_hash)
    command = [*boss.PhaseCommand(executable, output, name, plan_hash, input_hash), "-Presentation"]
    raw, peer, finished, launch_hash = boss.LaunchPhase(
        output, name, plan_hash, input_hash, executable, timeout, Command=command,
    )
    output_hash = boss.sha256(boss.file_bytes(archive, boss.MAX_BYTES))
    require(edit or output_hash == input_hash, "read-only reopen modified the restored part")
    receipt = boss.PhaseReceipt(
        raw, peer, finished, launch_hash, name, plan, plan_hash, input_hash, output_hash, previous,
    )
    sidecar_hash = boss.sha256(boss.file_bytes(phase_dir / "Presentation.json", 1024 * 1024))
    verify_phase(output, name, sidecar_hash, receipt, plan)
    if edit:
        boss.CopyEvidence(archive, restored, output_hash)
    receipt_path = output / f"{name.title()}.json"
    boss.write_record(receipt_path, receipt)
    return digest(receipt_path), sidecar_hash, output_hash


def collect(args, pins, executable):
    plan_hash, binding_hash = args.plan_sha256, args.binding_sha256
    witness = args.witness.resolve()
    binding, plan = verify_packet(witness, plan_hash, binding_hash)
    installation = boss.InstallPins(executable)
    require(plan["image_sha256"] == installation[executable.name], "installed SOLIDWORKS image differs from plan")
    with boss.OracleLease():
        boss.CheckStopped()
        output = boss.PrepareOutput(witness, args.output, plan, plan_hash)
        try:
            boss.CopyEvidence(witness / "Binding.json", output / "Binding.json", binding_hash)
            if request_hash := binding["request_sha256"]:
                boss.CopyEvidence(witness / "Request.json", output / "Request.json", request_hash)
            collector = output / "Collector.json"
            boss.write_record(collector, {
                "revision": args.collector_revision, "sources": pins, "installation": installation,
                "binding_sha256": binding_hash,
            })
            edit, edit_sidecar, saved = phase(
                output, "edit", plan, plan_hash, plan["candidate_sha256"], executable, args.timeout_seconds,
            )
            reopen, reopen_sidecar, _ = phase(
                output, "reopen", plan, plan_hash, saved, executable, args.timeout_seconds, edit,
            )
            require(sources(args.collector_revision) == pins and boss.InstallPins(executable) == installation,
                    "collector or installed file changed during measurement")
            result = verify_collection(output, binding_hash, plan_hash, edit, reopen, edit_sidecar, reopen_sidecar)
            result["collector_sha256"] = digest(collector)
            result_path = output / "PresentationResult.json"
            boss.write_record(result_path, result)
            return {"result_sha256": digest(result_path), **result}
        except Exception as error:
            boss.write_record(output / "Failure.json", {"error": type(error).__name__, "reason": str(error)[:4096]})
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collector-revision", required=True)
    parser.add_argument("--compile-only", action="store_true")
    parser.add_argument("--witness", type=Path)
    parser.add_argument("--plan-sha256")
    parser.add_argument("--binding-sha256")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout-seconds", type=int, default=300)
    args = parser.parse_args()
    native = (args.witness, args.plan_sha256, args.binding_sha256, args.output)
    if (args.compile_only and any(native)) or (not args.compile_only and not all(native)):
        parser.error("native mode requires all four witness and output arguments, compile-only takes none")
    if sys.platform != "win32" or not 1 <= args.timeout_seconds <= 3600:
        parser.error("expected a Windows host and a phase timeout from 1 to 3600 seconds")
    try:
        pins = sources(args.collector_revision)
        executable = boss.registered_executable()
        if args.compile_only:
            command = [*boss.PhaseCommand(executable), "-Presentation"]
            subprocess.run(command, env=boss.PhaseEnv(), check=True, timeout=120)
        else:
            print(boss.canonical(collect(args, pins, executable)))
    except Exception as error:
        parser.exit(1, f"presentation witness refused: {error}\n")


if __name__ == "__main__":
    main()
