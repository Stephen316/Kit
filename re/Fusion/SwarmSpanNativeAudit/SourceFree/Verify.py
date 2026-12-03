import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from CheckArchive import check_public, check_typed


ROOT = Path(__file__).resolve().parent
CONSTRUCTOR = Path("re/Fusion/SourceFreeSpanEdit/Generate.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def command(args, cwd, environment):
    return subprocess.run([sys.executable, "-B", *map(str, args)], cwd=cwd,
                          env=environment, capture_output=True, encoding="utf-8", timeout=120)


def verify_revision(root, revision, sources):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    assert git("rev-parse", "HEAD") == revision, f"{root.name}: unpinned checkout"
    assert not git("status", "--porcelain", "--", *sources), f"{root.name}: dirty pinned sources"


def verify_case(item, arguments, env, open_document):
    name = item["name"]
    assert name.isalnum()
    directory = arguments.output / name
    directory.mkdir()
    request_path = directory / "Request.json"
    candidate = directory / "Candidate.f3d"
    request = item["request"]
    request_path.write_bytes((json.dumps(request, sort_keys=True) + "\n").encode())
    generated = command((ROOT / "RunGuarded.py", arguments.producer / CONSTRUCTOR,
                         request_path, candidate), directory, env)
    assert generated.returncode == 0, generated.stderr
    producer_result = json.loads(generated.stdout)
    assert producer_result["candidate_sha256"] == digest(candidate)
    assert producer_result["request_sha256"] == digest(request_path)
    assert producer_result["vendor_loadable"] is producer_result["application_usable"] is False
    document = open_document(candidate, strict=True)
    expected = check_public(document, request)
    native_shapes = check_typed(candidate.read_bytes(), expected)
    cli_json = directory / "Decoding.json"
    decoded = command(("-m", "convert", "decode", candidate, "--output", cli_json), directory, env)
    assert decoded.returncode == 0, decoded.stderr
    report = json.loads(cli_json.read_bytes())
    assert report["partial"] is False and report["layer"] == "neutral"
    assert type(document).from_json(json.dumps(report["document"])) == document
    interchange = directory / "Document.json"
    interchange_bytes = document.to_json().encode()
    interchange.write_bytes(interchange_bytes)
    assert open_document(interchange, strict=True) == document
    destination = directory / "Protected.f3d"
    sentinel = b"occupied target for dedicated offline verification"
    destination.write_bytes(sentinel)
    refused = command(("-m", "convert", "convert", interchange, destination,
                       "--overwrite", "--json"), directory, env)
    assert refused.returncode == 1 and not refused.stdout
    refusal = json.loads(refused.stderr)["message"]
    assert "conversion-ready" in refusal
    assert destination.read_bytes() == sentinel and interchange.read_bytes() == interchange_bytes
    assert digest(candidate) == producer_result["candidate_sha256"]
    return {"case": name, "held_out": item["held_out"], "request_sha256": digest(request_path),
            "candidate_sha256": digest(candidate), "typed_snapshot_roots": native_shapes,
            "expected_geometry": expected, "sdk_cli_json_exact": True,
            "native_archive_input_reads": 0, "native_conversion_refusal": refusal,
            "destination_unchanged": True, "native_acceptance": False}


def run(arguments):
    for key in ("producer", "sdk", "output"):
        setattr(arguments, key, getattr(arguments, key).resolve())
    requests = ROOT / "Requests.json"
    plan = json.loads(requests.read_bytes())
    verify_revision(arguments.producer, plan["producer_revision"], (CONSTRUCTOR.parent.as_posix(),))
    verify_revision(arguments.sdk, plan["sdk_revision"], ("src/convert", "src/interchange"))
    sys.path.insert(0, str(arguments.sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(arguments.sdk / "src")
    environment = {**os.environ, "PYTHONPATH": str(arguments.sdk / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    arguments.output.mkdir()
    results = [verify_case(item, arguments, environment, convert.open_document) for item in plan["cases"]]
    archive = {"producer_revision": plan["producer_revision"], "sdk_revision": plan["sdk_revision"],
               "constructor_sha256": digest(arguments.producer / CONSTRUCTOR),
               "frozen_requests_sha256": digest(requests),
               "verification_scripts": {name: digest(ROOT / name) for name in
                                        ("RunGuarded.py", "CheckArchive.py", "Verify.py")},
               "python": sys.version.split()[0], "cases": results,
               "vendor_loadable": False, "application_usable": False}
    print(json.dumps(archive, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run independently frozen source-free Fusion requests.")
    parser.add_argument("--producer", type=Path, required=True)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args())
