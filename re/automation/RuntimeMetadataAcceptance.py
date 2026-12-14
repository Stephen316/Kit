import json
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[2]
    directory = Path(sys.argv[1]).resolve()
    checkout = directory / "Checkout"
    checkout.mkdir()
    for args in (("init",), ("config", "user.name", "Runtime Metadata"), ("config", "user.email", "runtime@example.invalid")):
        subprocess.run(["git", "-C", str(checkout), *args], check=True, capture_output=True)
    for name in ("pyproject.toml", "uv.lock"):
        (checkout / name).write_bytes((root / name).read_bytes())
    (checkout / "src").mkdir()
    (checkout / "src" / "Present.py").write_text("pass\n")
    for args in (("add", "."), ("commit", "-m", "runtime fixture"), ("sparse-checkout", "set", "--no-cone", "/src/")):
        subprocess.run(["git", "-C", str(checkout), *args], check=True, capture_output=True)
    command = [sys.executable, "-B", str(root / "re/automation/RuntimeMetadata.py"), "--root", str(checkout)]
    rejected = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if rejected.returncode != 2 or not all(name in rejected.stderr for name in ("pyproject.toml", "uv.lock")):
        raise RuntimeError("sparse runtime metadata omission did not fail before dispatch")
    for args in (("sparse-checkout", "add", "/pyproject.toml", "/uv.lock"),):
        subprocess.run(["git", "-C", str(checkout), *args], check=True, capture_output=True)
    accepted = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if accepted.returncode or json.loads(accepted.stdout)["status"] != "ready":
        raise RuntimeError("complete sparse runtime was not accepted")
    sys.path.insert(0, str(root / "re/automation"))
    from EncoderRoundTrip.CatalogueProgramme import main as programme
    checks = []
    for name in ("pyproject.toml", "uv.lock"):
        path = checkout / name
        content = path.read_bytes()
        path.unlink()
        output = directory / ("Missing-" + name)
        try:
            programme(checkout, output, 60, [], False, False, False)
        except ValueError as error:
            if name not in str(error) or output.exists():
                raise RuntimeError("programme mutated state before metadata rejection") from error
        else:
            raise RuntimeError("programme accepted missing fingerprint metadata")
        path.write_bytes(content)
        checks.append(name)
    print(json.dumps({"sparse_omission_rejected": True, "restored_sparse_accepted": True, "programme_rejected_before_output": checks}))


if __name__ == "__main__":
    main()
