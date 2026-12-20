# SPDX-License-Identifier: MIT
from hashlib import file_digest
from pathlib import Path
from traceback import format_exc

from ApplicationWorkers.ApplicationProtocol import write_record
from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
from Records import digest, read_record


def file_pin(path):
    if path.is_symlink() or path.is_junction() or not path.is_file():
        raise ValueError(f"catalogue checkpoint requires a regular evidence file: {path.name}")
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def owned_path(root, relative):
    path = root / relative
    if not path.is_relative_to(root) or path.resolve(strict=True) != path:
        raise ValueError("catalogue checkpoint path escapes its owned evidence")
    if any(part.is_symlink() or part.is_junction() for part in (path, *path.parents) if part.is_relative_to(root)):
        raise ValueError("catalogue checkpoint evidence must not use linked paths")
    return path


def verify_case(case, output):
    try:
        return VerifySolid(case, output)
    except Exception as error:
        return {"case": case, "native_rejection": str(error) if isinstance(error, ValueError) else f"{type(error).__name__}: {error}",
                "rejection_stage": "verification", "traceback": format_exc()}


class CatalogueCheckpoints:
    def __init__(self, run, execution, host, sources, *, read_only=False):
        self.run = run.resolve(strict=True)
        self.binding = {
            "execution": execution,
            "source_pins_sha256": digest(sources),
            "host_sha256": digest(host),
            "native_binaries_sha256": {
                key: file_pin(Path(host[key]).resolve(strict=True))
                for key in ("executable", "interop_assembly")
            },
        }
        self.stock = Path(__file__).resolve().parents[5] / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
        parent = self.run / "NativeCheckpoints"
        if not read_only:
            parent.mkdir(exist_ok=True)
        owned_path(self.run, parent.name)
        directory = parent / digest(self.binding)
        if not read_only:
            directory.mkdir(exist_ok=True)
        self.directory = owned_path(self.run, directory.relative_to(self.run))
        self.reports = {}
        self.reused = set()

    def _cases(self, capture, rows):
        cases = []
        for row in rows:
            output = owned_path(capture, Path(row["output"]).relative_to(capture))
            configuration = owned_path(output, "ConfiguredCase.json")
            if configuration != Path(row["configuration"]):
                raise ValueError("catalogue checkpoint configuration path differs from group manifest")
            case = read_record(configuration)
            cases.append((case, output, configuration))
        return cases

    def _inspect(self, capture, manifest_path, allowed, exhausted):
        manifest = read_record(manifest_path)
        if manifest.get("schema") != 1 or not 1 <= len(manifest["cases"]) <= 12:
            raise ValueError("catalogue checkpoint group manifest is invalid")
        cases = self._cases(capture, manifest["cases"])
        case_ids = [digest(case) for case, _, _ in cases]
        if len(set(case_ids)) != len(case_ids) or not set(case_ids) <= allowed:
            raise ValueError("catalogue checkpoint does not match the scheduled cases")
        pins = {manifest_path: file_pin(manifest_path)}
        stock_pin = file_pin(self.stock)
        reports = {}
        if exhausted is not None:
            recovery = owned_path(capture, manifest_path.with_suffix(".Recovery.json").name)
            value = read_record(recovery)
            phase = value["phase"]
            if value["status"] != "exhausted" or phase not in ("first", "second") or value["attempts"][phase] != 3:
                raise ValueError("catalogue checkpoint recovery does not prove exhaustion")
            failures = value["failures"]
            if [item["attempt"] for item in failures if item["phase"] == phase] != [1, 2, 3]:
                raise ValueError("catalogue checkpoint does not bind three failed attempts")
            pins[recovery] = file_pin(recovery)
            for item in failures:
                lifetime = Path(item["folder"]) / "Lifetime.json"
                lifetime = owned_path(capture, lifetime.relative_to(capture))
                life = read_record(lifetime)
                if (life["phase"] != item["phase"] or life["exit_observed"] is not True
                    or not life.get("retry_kind") or file_pin(lifetime) != item["lifetime_sha256"]):
                    raise ValueError("catalogue checkpoint failure lacks confirmed owned exit")
                pins[lifetime] = item["lifetime_sha256"]
            for case, _, configuration in cases:
                pins[configuration] = file_pin(configuration)
                reports[digest(case)] = {"case": case, "native_rejection": exhausted}
        else:
            for case, output, configuration in cases:
                paths = [configuration]
                for phase in ("first", "second"):
                    owner = owned_path(output, phase + "-owner.json")
                    native = owned_path(output, phase + "-native.json")
                    if read_record(owner)["manifest_sha256"] != pins[manifest_path]:
                        raise ValueError("catalogue checkpoint owner does not bind the group manifest")
                    paths.extend((owner, native))
                    observed = read_record(native)
                    roster = {Path(item["path"]): item["sha256"] for item in observed["retained_documents"]}
                    if (roster.pop(self.stock, None) != stock_pin
                        or any(observed[key]["native_sha256"] != stock_pin
                               for key in ("healthy_control_before", "healthy_control_after"))):
                        raise ValueError("catalogue checkpoint stock control hash differs")
                    paths.extend(owned_path(capture, path.relative_to(capture)) for path in roster)
                    for row in observed.get("reopen_copies", []):
                        for key in ("source_path", "copy_path"):
                            paths.append(owned_path(capture, Path(row[key]).relative_to(capture)))
                recipe = owned_path(output, case["recipe"])
                paths.extend(
                    owned_path(recipe, name)
                    for name in ("first.json", "measurements.json", "receipt.json")
                )
                for path in paths:
                    if path not in pins:
                        pins[path] = file_pin(path)
                report = verify_case(case, output)
                for witness in report.get("curve_geometry_witnesses", []):
                    path = owned_path(capture, Path(witness["path"]).relative_to(capture))
                    pin = file_pin(path)
                    if pin != witness["sha256"]:
                        raise ValueError("catalogue checkpoint curve witness differs")
                    pins[path] = pin
                reports[digest(case)] = report
        record = {
            "schema": 1,
            "binding_sha256": digest(self.binding),
            "capture": capture.relative_to(self.run).as_posix(),
            "group_manifest": manifest_path.name,
            "files": {path.relative_to(capture).as_posix(): pin for path, pin in pins.items()},
            "stock_control_sha256": stock_pin,
            "outcomes": {case: report.get("native_rejection") for case, report in reports.items()},
            "exhausted": exhausted,
        }
        return record, reports

    def _remember(self, key, reports, reused):
        if self.reports.keys() & reports.keys():
            raise ValueError("catalogue checkpoints contain overlapping completed groups")
        for case, report in reports.items():
            self.reports[case] = {
                **report, "desktop_checkpoint": {"sha256": key, "reused": reused},
            }
        if reused:
            self.reused.update(reports)

    def load(self, cases):
        self.allowed = {digest(case) for case in cases}
        for path in sorted(self.directory.glob("*.json")):
            path = owned_path(self.directory, path.name)
            record = read_record(path)
            if path.stem != digest(record) or record["binding_sha256"] != digest(self.binding):
                raise ValueError("catalogue checkpoint digest or capture binding differs")
            capture = owned_path(self.run, record["capture"])
            relative = capture.relative_to(self.run)
            if len(relative.parts) != 3 or relative.parts[0] != "NativeAttempts" or capture.name != "Capture":
                raise ValueError("catalogue checkpoint must refer to an owned native attempt")
            manifest = owned_path(capture, record["group_manifest"])
            current, reports = self._inspect(capture, manifest, self.allowed, record["exhausted"])
            if current != record:
                raise ValueError("catalogue checkpoint native evidence changed")
            self._remember(path.stem, reports, reused=True)

    def seal(self, group, exhausted=None):
        capture = group.path.parent
        record, reports = self._inspect(capture, group.path, self.allowed, exhausted)
        key = digest(record)
        write_record(self.directory / (key + ".json"), record)
        self._remember(key, reports, reused=False)
