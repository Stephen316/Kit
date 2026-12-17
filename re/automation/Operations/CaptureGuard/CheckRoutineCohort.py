import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile

from ParallelHost import RoutineHost
from VariantAcceptance import VariantAcceptance


def check(directory):
    root = pathlib.Path(__file__).resolve().parents[4]
    if directory:
        directory = directory.resolve()
        source = directory / "Fresh.json"
        source.write_text(json.dumps(dict(
            verification_mode="fresh_process", executable=sys.executable,
            interop_assembly=sys.executable, desktop_workers=3, desktop_group_size=1,
            desktop_schedule="staggered", desktop_oracle_wait_seconds=1800)))
        original = source.read_bytes()
        selected = dict(path=str(source), sha256=hashlib.sha256(original).hexdigest())
        host, record = RoutineHost(directory, selected)
        assert RoutineHost(directory, selected) == (host, record)
        assert hashlib.sha256(host.read_bytes()).hexdigest() == record["sha256"]
        assert source.read_bytes() == original
        config = json.loads(host.read_bytes())
        assert config["routine_owner"] == "batch" and config["verification_mode"] == "document_reopen"
        assert not any(key.startswith("desktop_") for key in config)
        command = [sys.executable, "-B", str(root / "re/automation/InferenceGrid/RunFeatureCatalogue.py"),
                   "--batch-format", "solidworks", "--catalogue", str(root / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json"),
                   "--author-samples", "--capture-mode", "discovery", "--prepare-only"]
        evidence = {}
        for name, path in (("Routine", host), ("Fresh", source)):
            run = directory / name
            argv = [*command, "--directory", str(run), "--solidworks-host", str(path)]
            result = subprocess.run(argv, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            output = directory / (name + ".log")
            output.write_bytes(result.stdout)
            plan_path = run / "AuthoringPlan.json"
            evidence[name] = dict(command=argv, exit_code=result.returncode, host=str(path),
                                  host_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                  stdout=str(output), stdout_sha256=hashlib.sha256(result.stdout).hexdigest(),
                                  plan=str(plan_path), plan_sha256=hashlib.sha256(plan_path.read_bytes()).hexdigest()
                                  if plan_path.is_file() else None)
            (directory / "PreparationManifest.json").write_text(json.dumps(evidence, indent=2))
            result.check_returncode()
            plan = json.loads(plan_path.read_bytes())
            if name == "Routine":
                assert plan["solidworks_verification_mode"] == "document_reopen" and plan["solidworks_batch_size"] == 1
            else:
                assert plan.get("solidworks_verification_mode", "fresh_process") == "fresh_process"
            assert not (run / "NativeAttempts").exists()
        gate = VariantAcceptance()
        cases = [dict(case=dict(recipe="P03", sample=i), verification_mode="document_reopen") for i in range(3)]
        gate.observe(dict(cases=cases, source="test", report="routine", job="capture"))
        assert not gate.table() and not gate.canary("test", ["P03"], cases, {})["accepted"]
        print("passed generated-host pin, routine and fresh cohort CLI preparation, and routine evidence exclusion")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path)
    output = parser.parse_args().output
    if output is None:
        with tempfile.TemporaryDirectory() as temporary:
            check(pathlib.Path(temporary))
    else:
        output.mkdir(parents=True, exist_ok=False)
        check(output)
