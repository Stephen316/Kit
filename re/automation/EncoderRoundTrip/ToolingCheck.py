import json
from collections import Counter
from tempfile import TemporaryDirectory
from pathlib import Path

from CatalogueReplay import choose_cases, json_bytes, pinned_file, replay_case
from GapRepair.BatchProbe import batch_probe
from InferenceInputs import parse_metadata, read_file, unique_object, validate_metadata
from InferenceGrid.Authoring.NativeReportChecks import CheckReports
from Sessions import write_private


class ParserRefusal(ValueError):
    pass


def expected_report(raw):
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError("native report exceeds its byte limit")
    value = json.loads(raw, object_pairs_hook=unique_object)
    if not isinstance(value, dict):
        raise ValueError("native report must be an object")
    if "cases" not in value:
        validate_metadata(value)
    else:
        cases = value["cases"]
        if not isinstance(cases, list) or not cases:
            raise ValueError("native report requires a nonempty case array")
        validate_metadata({**value, "cases": [None] * len(cases)})
        for case in cases:
            validate_metadata(case, depth=2)
    return value


def verify_parser(peer, raw):
    try:
        expected = expected_report(raw)
    except (ValueError, RecursionError):
        if peer(raw) != {"status": "rejected"}:
            raise AssertionError("candidate weakened native report rejection guards")
        raise ValueError("native report rejected by trusted policy") from None
    result = peer(raw)
    if json_bytes(result) != json_bytes({"status": "parsed", "report": expected}):
        raise ParserRefusal("candidate rejected or changed a valid native report")
    return expected


def run_probe(root, tree, source, digest, store, image, output, stop):
    from CatalogueReplay import sha256

    if stop():
        raise InterruptedError("tooling replay paused")
    probe = root / "re/automation/EncoderRoundTrip/ToolingProbe.py"
    parser_hash = sha256((tree / "re/automation/InferenceGrid/Authoring/NativeReport.py").read_bytes())
    if output.exists():
        checked = parse_metadata(read_file(output / "Check.json", 1024 * 1024))
        if (checked.get("catalogue_sha256") != digest or checked.get("parser_sha256") != parser_hash
                or checked.get("image") != image):
            raise ValueError("tooling replay differs from its saved parser or catalogue")
        for name, pin in checked["files"].items():
            path = output / name
            if not path.resolve().is_relative_to(output.resolve()) or sha256(read_file(path, 96 * 1024 * 1024)) != pin:
                raise ValueError("saved tooling replay evidence changed")
        if "Replay.json" not in checked["files"]:
            raise ValueError("saved tooling replay is incomplete")
        return checked
    with TemporaryDirectory(prefix=".tooling-check-", dir=output.parent) as temporary:
        staged = Path(temporary)
        parser_failed = False
        try:
            with batch_probe(tree, image, probe, stop=stop) as peer:
                def parser(raw):
                    nonlocal parser_failed
                    try:
                        return verify_parser(peer, raw)
                    except (ParserRefusal, AssertionError):
                        parser_failed = True
                        raise
                checks = CheckReports(parser)
                report = parse_metadata(pinned_file(source, digest))
                cases = choose_cases(report, [])
                outcomes = []
                for case in cases:
                    if stop():
                        raise InterruptedError("tooling replay paused")
                    outcomes.append(replay_case(case, store, staged, report_parser=parser))
            counts = Counter()
            for outcome in outcomes:
                counts.update(outcome["status_counts"])
            result = {"status": "passed", "guard_checks": checks, "cases": len(cases),
                      "status_counts": dict(counts), "native_acceptance": "not_established",
                      "catalogue_sha256": digest, "parser_sha256": parser_hash, "image": image}
            write_private(staged / "Replay.json", {**result, "status": "decode_unresolved",
                          "archives": sum(counts.values()), "cases": outcomes,
                          "portable_complete": False, "catalogue_sha256": digest})
            if output.exists():
                raise ValueError("tooling replay output already exists")
            result["files"] = {path.relative_to(staged).as_posix(): sha256(path.read_bytes())
                               for path in staged.rglob("*") if path.is_file()}
            write_private(staged / "Check.json", result)
            staged.rename(output)
            return result
        except InterruptedError:
            raise
        except (OSError, ValueError, AssertionError, RuntimeError) as error:
            if stop():
                raise InterruptedError("tooling replay paused") from error
            import traceback
            return {"status": "failed", "failure_class": type(error).__name__,
                    "parser_failed": parser_failed,
                    "diagnostic_sha256": sha256(str(error).encode()),
                    "frames": [{"module": Path(frame.filename).name, "line": frame.lineno}
                               for frame in traceback.extract_tb(error.__traceback__)[-8:]]}
