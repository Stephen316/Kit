# SPDX-License-Identifier: MIT
from collections import Counter
from pathlib import Path

from Records import digest, read_record
from Sessions import read_bounded


def cohort(row):
    case = read_record(Path(row["configuration"]))
    program = case.get("options", {}).get("program") or {}
    operation = program.get("operation", {})
    return digest([case["recipe"], case.get("mode"), operation.get("kind")])


def split_canaries(rows, known):
    known = set(known)
    keys = [cohort(row) for row in rows]
    repeated = Counter(keys)
    canaries, pending = [], []
    for row, key in zip(rows, keys, strict=True):
        if key not in known and repeated[key] > 1:
            canaries.append(row)
            known.add(key)
        else:
            pending.append(row)
    return canaries, pending


def phase_failure(manifest, phase, pid):
    matches = []
    for row in read_record(Path(manifest))["cases"]:
        folder = Path(row["output"])
        path = folder / (phase + "-timings.json")
        if not path.is_file():
            continue
        if folder.is_symlink() or folder.is_junction() or path.is_symlink() or path.is_junction():
            raise ValueError("catalogue failure timing receipt is linked")
        value = read_bounded(path)
        if not isinstance(value, dict) or type(value.get("completed")) is not bool:
            raise ValueError("catalogue failure timing is malformed")
        if value["completed"]:
            continue
        if (value.get("phase") != phase or value.get("pid") != pid
            or not isinstance(value.get("failure"), str) or not value["failure"]):
            raise ValueError("catalogue failure timing receipt does not bind its phase")
        case = read_record(Path(row["configuration"]))
        matches.append({
            "case_pin": digest(case),
            "cohort": cohort(row),
            "stage": value.get("failed_stage"),
            "primary": value["failure"][:4096],
            "document_cleanup_failures": [
                str(error)[:2048] for error in (value.get("document_cleanup_failures") or [])[:4]
            ],
        })
    if len(matches) > 1:
        raise ValueError("catalogue failure timing has multiple primary cases")
    return matches[0] if matches else None


class DesktopCaseFailure(RuntimeError):
    def __init__(self, folder, primary):
        self.folder = folder
        self.primary = primary
        reason = primary["primary"].splitlines()[0][:700]
        super().__init__(f"catalogue case failed at {primary['stage']}: {reason}")

def circuit(case_pin, key, reason, witness):
    return {
        "case_sha256": case_pin,
        "diagnostic": reason,
        "witness": witness,
        "fingerprint": digest([key, case_pin, reason, witness]),
    }


def blocked_rows(manifest, circuits, rejected):
    rows = []
    for row in manifest:
        if row["configuration"] in rejected:
            continue
        failure = circuits.get(cohort(row))
        if failure is None:
            rows.append(row)
        else:
            rejected.setdefault(row["configuration"],
                "not run because its builder cohort canary failed: " + failure["fingerprint"])
    return rows


def retained_case_failures(checkpoints, rows, rejected):
    if checkpoints is None:
        return {}
    from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import file_pin, owned_path

    allowed = {digest(read_record(row["configuration"])): row for row in rows}
    directory = checkpoints.directory / "CaseFailures"
    if not directory.exists():
        return {}
    owned_path(checkpoints.run, directory.relative_to(checkpoints.run))
    circuits = {}
    for path in sorted(directory.glob("*.json")):
        path = owned_path(checkpoints.run, path.relative_to(checkpoints.run))
        record = read_bounded(path)
        case_pin = record["case_sha256"]
        if path.stem != case_pin or case_pin not in allowed or type(record["cohort_blocker"]) is not bool:
            raise ValueError("catalogue failure record is outside its retained batch")
        row = allowed[case_pin]
        receipt = owned_path(checkpoints.run, record["lifetime"])
        manifest = owned_path(checkpoints.run, record["manifest"])
        relative = receipt.relative_to(checkpoints.run)
        if (
            len(relative.parts) != 5 or relative.parts[0] != "NativeAttempts"
            or relative.parts[2] != "Capture" or receipt.name != "Lifetime.json"
            or manifest.parent != receipt.parent.parent
            or file_pin(receipt) != record["lifetime_sha256"]
        ):
            raise ValueError("catalogue owned failure evidence changed")
        life = read_bounded(receipt)
        primary = life["primary_case_failure"]
        key = cohort(row)
        retained_rows = read_record(manifest)["cases"]
        retained_cases = [
            digest(read_record(owned_path(manifest.parent, Path(item["configuration"]).relative_to(manifest.parent))))
            for item in retained_rows
        ]
        if (
            life["exit_observed"] is not True or life.get("retry_kind") is not None
            or life.get("phase") not in {"first", "second"}
            or file_pin(manifest) != life["manifest_sha256"]
            or primary["case_pin"] != case_pin or primary["cohort"] != key
            or retained_cases.count(case_pin) != 1
            or record["cohort_blocker"] and len(retained_cases) != 1
        ):
            raise ValueError("catalogue retained failure does not bind its classified owned case")
        failure = str(DesktopCaseFailure(receipt.parent, primary))
        if record["cohort_blocker"]:
            circuits[key] = circuit(case_pin, key, failure, record["lifetime_sha256"])
        rejected[row["configuration"]] = failure
    return circuits


def retain_case_failure(checkpoints, error, manifest, *, cohort_blocker):
    if checkpoints is None:
        return
    from ApplicationWorkers.ApplicationProtocol import write_record
    from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import file_pin, owned_path

    directory = checkpoints.directory / "CaseFailures"
    directory.mkdir(exist_ok=True)
    owned_path(checkpoints.run, directory.relative_to(checkpoints.run))
    receipt = error.folder / "Lifetime.json"
    relative = receipt.relative_to(checkpoints.run)
    receipt = owned_path(checkpoints.run, relative)
    manifest = owned_path(checkpoints.run, manifest.relative_to(checkpoints.run))
    case_pin = error.primary["case_pin"]
    write_record(directory / (case_pin + ".json"), {
        "case_sha256": case_pin,
        "cohort_blocker": cohort_blocker,
        "manifest": manifest.relative_to(checkpoints.run).as_posix(),
        "lifetime": relative.as_posix(),
        "lifetime_sha256": file_pin(receipt),
    })
