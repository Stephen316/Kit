from importlib import import_module
import math
import os
from pathlib import Path, PureWindowsPath
import platform
import shutil
import sys
import tempfile
from time import perf_counter_ns
import zlib

from ApplicationWorkers.ApplicationProtocol import exclusive_rename, sync_directory
from Corpus import git
from EncoderRoundTrip.Artifacts import (
    DOCUMENT_LIMIT,
    NATIVE_LIMIT,
    absolute,
    canonical_json,
    digest,
    exists,
    require_directory,
    write_artifact,
)
from EncoderRoundTrip.Source import _without_source_archive, decode_document, decode_writer_input, encode_writer_input, restore_neutral
from NativeAcceptance.Records import ReadBytes


APPLICATIONS = {
    "solidworks": ("solidworks.sldprt", ".SLDPRT", "EncoderRoundTrip.Solidworks"),
    "fusion": ("fusion.f3d", ".f3d", "EncoderRoundTrip.Fusion"),
}
ROLES = ("reconstruction", "edited")
WRITER_INPUT_HASHES = "writer_input_sha256"
WRITTEN_AT = 1767225600
LOCATOR_ROOT = PureWindowsPath(r"C:\KitEncoderRoundTrip")
SDK_INPUT_SUFFIXES = {".py", ".json", ".xz"}
SHARED_INPUTS = (
    "re/automation/ApplicationWorkers/ApplicationProtocol.py",
    "re/automation/Corpus.py",
    "re/automation/NativeAcceptance/Records.py",
    "re/automation/NativeAcceptance/WindowsSnapshot.py",
)
IDENTITY_FIELDS = (
    "schema",
    "application",
    "sdk_revision",
    "sdk_sources_sha256",
    "runtime",
    "source_sha256",
    "neutral_sha256",
    "candidate_sha256",
    "edit",
    "written_at",
    "native_locators",
)


def _edit_depth(edit):
    if not isinstance(edit, dict) or set(edit) != {"dimension", "value_mm"}:
        raise ValueError("edit requires exactly dimension and value_mm")
    value = edit["value_mm"]
    try:
        numeric = float(value) if type(value) in (int, float) else math.nan
    except OverflowError as error:
        raise ValueError("extrusion depth exceeds the millimetre domain") from error
    if (
        edit["dimension"] != "depth"
        or not math.isfinite(numeric)
        or numeric <= 0
    ):
        raise ValueError("edit must set a finite positive extrusion depth in millimetres")
    return {"dimension": "depth", "value_mm": numeric}


def _error(error, status, stage, started):
    return {
        "status": status,
        "stage": stage,
        "error_type": type(error).__name__,
        "reason": str(error)[:2048],
        "elapsed_ns": perf_counter_ns() - started,
    }


def _restore_snapshot(content, format_id, snapshot):
    from convert.adapters.solidworks.Core.Adapter import KSourceBytesKey

    if format_id != "solidworks.sldprt" or snapshot["source_sha256"] != digest(content):
        raise ValueError("writer source differs from the campaign decode")
    neutral = ReadBytes(snapshot["path"], DOCUMENT_LIMIT)
    if digest(neutral) != snapshot["neutral_sha256"]:
        raise ValueError("campaign writer neutral bytes changed")
    comparison = (KSourceBytesKey, content) if snapshot["comparison_only_archive"] else None
    document = restore_neutral(neutral, comparison)
    if document.source.sha256 != snapshot["source_sha256"] or document.source.format_id != format_id:
        raise ValueError("campaign writer document differs from its pinned source")
    return document, neutral


class CampaignWriterSource:
    def __init__(self, root, source, snapshot):
        self.root, self.source, self.snapshot = root, source, snapshot
        began = perf_counter_ns()
        self.checkout = _checkout_identity(root, APPLICATIONS["solidworks"][2])
        self.checkout_seconds = (perf_counter_ns() - began) / 1e9
        if self.checkout != snapshot["checkout"]:
            raise ValueError("writer worker started against a different campaign SDK epoch")
        began = perf_counter_ns()
        content = ReadBytes(source, NATIVE_LIMIT)
        self.document, self.neutral = _restore_snapshot(content, "solidworks.sldprt", snapshot)
        self.restore_seconds = (perf_counter_ns() - began) / 1e9

    def request(self, root, source, application, snapshot):
        if (root, source, application, snapshot) != (self.root, self.source, "solidworks", self.snapshot):
            raise ValueError("writer worker received a request outside its pinned campaign")
        return self.checkout

    def verify_document(self, source):
        content = ReadBytes(source, NATIVE_LIMIT)
        document, comparison = _without_source_archive(self.document, content)
        if (
            digest(content) != self.snapshot["source_sha256"]
            or (comparison is not None) != self.snapshot["comparison_only_archive"]
            or canonical_json(document.to_dict()) != self.neutral
        ):
            raise ValueError("worker's cached typed source changed during candidate generation")


def _read_source(source, format_id, suffix, directory, snapshot=None, campaign_source=None):
    started = perf_counter_ns()
    stage = "read_native"
    evidence = {}
    try:
        if source.suffix.casefold() != suffix.casefold():
            raise ValueError(f"source must be a {suffix} native file")
        content = ReadBytes(source, NATIVE_LIMIT)
        evidence = {"name": source.name, "sha256": digest(content), "bytes": len(content)}
        stage = "decode_native"
        if snapshot is None:
            document, neutral, comparison_only_archive = decode_document(content, format_id)
        else:
            comparison_only_archive = snapshot["comparison_only_archive"]
            if campaign_source is None:
                document, neutral = _restore_snapshot(content, format_id, snapshot)
            else:
                if evidence["sha256"] != snapshot["source_sha256"]:
                    raise ValueError("writer source differs from the campaign decode")
                document, neutral = campaign_source.document, campaign_source.neutral
        stage = "persist_neutral"
        artifact = write_artifact(directory, "document.json", neutral)
        return document, {
            **evidence,
            "status": "decoded",
            "neutral": artifact,
            "comparison_only_archive_in_memory": comparison_only_archive,
            "elapsed_ns": perf_counter_ns() - started,
        }
    except ValueError as error:
        return None, {**evidence, **_error(error, "rejected", stage, started)}
    except OSError as error:
        if stage == "persist_neutral":
            raise
        return None, {**evidence, **_error(error, "failed", stage, started)}
    except Exception as error:
        return None, {**evidence, **_error(error, "failed", stage, started)}


def writer_input_name(role):
    return role + "-writer-input.json"


def prepared_writer_hooks(adapter):
    prepare = getattr(adapter, "prepare_generation_input", None)
    emit = getattr(adapter, "generate_prepared_candidate", None)
    if (prepare is not None or emit is not None) and (
        not callable(prepare) or not callable(emit)
    ):
        raise TypeError("candidate adapter must provide both prepared writer hooks")
    return prepare, emit


def _candidate(document, edit, locator, module_name, directory, reconstruction_sha256=None):
    started = perf_counter_ns()
    stage = "load_generator"
    evidence = {}
    try:
        try:
            adapter = import_module(module_name)
        except ModuleNotFoundError as error:
            if error.name != module_name:
                raise
            raise ValueError(f"candidate generator unavailable: {module_name}") from error
        settings = {"native_locator": str(locator), "written_at": WRITTEN_AT}
        prepare, emit = prepared_writer_hooks(adapter)
        if prepare is None:
            stage = "generate_candidate"
            payload = adapter.generate_candidate(document, edit, **settings)
        else:
            stage = "prepare_writer_input"
            prepared = prepare(document, edit, **settings)
            stage = "validate_writer_input"
            encoded = encode_writer_input(prepared)
            stage = "persist_writer_input"
            name = writer_input_name(locator.stem)
            artifact = write_artifact(directory, name, encoded)
            persisted = ReadBytes(directory / name, DOCUMENT_LIMIT)
            if len(persisted) != artifact["bytes"] or digest(persisted) != artifact["sha256"]:
                raise ValueError("prepared writer document changed after persistence")
            evidence["writer_input"] = artifact
            stage = "validate_writer_input"
            prepared = decode_writer_input(
                persisted, document.source.format_id, document.source.sha256
            )
            stage = "generate_candidate"
            payload = emit(prepared, **settings)
        stage = "validate_candidate"
        if type(payload) is not bytes or not 1 <= len(payload) <= NATIVE_LIMIT:
            raise TypeError("candidate generator must return one nonempty native byte payload of at most 256 MiB")
        payload_sha256 = digest(payload)
        if payload_sha256 == reconstruction_sha256:
            raise ValueError("edited candidate equals the reconstruction bytes")
    except ValueError as error:
        if stage == "persist_writer_input":
            raise
        unsupported = stage in ("load_generator", "prepare_writer_input", "generate_candidate")
        status = "unsupported" if unsupported else "failed"
        return {**evidence, **_error(error, status, stage, started)}
    except OSError as error:
        if stage == "persist_writer_input":
            raise
        return {**evidence, **_error(error, "failed", stage, started)}
    except Exception as error:
        return {**evidence, **_error(error, "failed", stage, started)}
    artifact = write_artifact(directory, locator.name, payload)
    return {
        **evidence,
        "status": "awaiting_native",
        "artifact": artifact,
        "elapsed_ns": perf_counter_ns() - started,
    }


def _checkout_identity(root, module_name):
    module_path = root / "re" / "automation" / (module_name.replace(".", "/") + ".py")
    files = {
        path for path in (root / "src").rglob("*") if path.suffix in SDK_INPUT_SUFFIXES
    }
    files.update(root / name for name in SHARED_INPUTS)
    files.update(Path(__file__).parent / name for name in ("Artifacts.py", "Command.py", "Pipeline.py", "Receipts.py", "Source.py"))
    files.update(
        path for name in ("CampaignOfflinePool.py", "DesktopPreparation.py", "DesktopReceipts.py")
        if (path := Path(__file__).parent / name).is_file()
    )
    if module_path.is_file():
        files.add(module_path)
    if module_name == "EncoderRoundTrip.Solidworks":
        preparation = root / "re" / "tooling" / "sw2026" / "PreparePlainPartEvidence.py"
        if preparation.is_file():
            files.add(preparation)
    if not (root / "src" / "convert" / "__init__.py").is_file():
        raise ValueError("round trip requires the trusted checkout's SDK sources")
    source_digests = {path.relative_to(root).as_posix(): digest(path.read_bytes()) for path in files}
    return {
        "sdk_revision": git(root, "rev-parse", "HEAD").decode("ascii").strip(),
        "sdk_sources_sha256": digest(canonical_json(source_digests)),
    }


def _runtime_identity(application):
    runtime = {
        "python": sys.version,
        "implementation": sys.implementation.name,
        "platform": sys.platform,
        "machine": platform.machine(),
        "zlib_build": zlib.ZLIB_VERSION,
        "zlib_runtime": zlib.ZLIB_RUNTIME_VERSION,
    }
    if application == "fusion":
        try:
            from compression.zstd import zstd_version
        except ImportError:
            zstd_version = None
        runtime["stdlib_zstd"] = zstd_version
    return runtime


def _identity(checkout, application, source, candidates, edit, locators):
    writer_hashes = {
        role: candidates[role].get("writer_input", {}).get("sha256") for role in ROLES
    }
    has_writer_inputs = any(writer_hashes.values())
    return {
        "schema": 2 if has_writer_inputs else 1,
        "application": application,
        **checkout,
        "runtime": _runtime_identity(application),
        "source_sha256": source.get("sha256"),
        "neutral_sha256": source.get("neutral", {}).get("sha256"),
        "candidate_sha256": {
            role: candidates[role].get("artifact", {}).get("sha256") for role in ROLES
        },
        "edit": edit,
        "written_at": WRITTEN_AT,
        "native_locators": {role: str(locators[role]) for role in ROLES},
        **({WRITER_INPUT_HASHES: writer_hashes} if has_writer_inputs else {}),
    }


def _locators(output, suffix, native_locator_directory):
    if native_locator_directory is None:
        parent = PureWindowsPath(output) if os.name == "nt" else LOCATOR_ROOT
    else:
        parent = PureWindowsPath(native_locator_directory)
    if not parent.is_absolute() or ".." in parent.parts:
        raise ValueError("native locator directory must be an absolute Windows path without parent traversal")
    return {role: parent / (role + suffix) for role in ROLES}


def run_round_trip(
    root, source, output, application, edit, *,
    native_locator_directory=None, writer_snapshot=None, _campaign_source=None,
):
    if application not in APPLICATIONS:
        raise ValueError("unknown round-trip application")
    edit = _edit_depth(edit)
    started = perf_counter_ns()
    root, source, output = absolute(root), absolute(source), absolute(output)
    if exists(output):
        raise FileExistsError(f"round-trip output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    require_directory(output.parent)
    format_id, suffix, module_name = APPLICATIONS[application]
    locators = _locators(output, suffix, native_locator_directory)
    checkout = (
        _checkout_identity(root, module_name) if _campaign_source is None
        else _campaign_source.request(root, source, application, writer_snapshot)
    )
    if writer_snapshot is not None and checkout != writer_snapshot["checkout"]:
        raise ValueError("SDK or pipeline sources differ from the campaign writer decode")
    directory = absolute(tempfile.mkdtemp(prefix=".encoder-round-trip-", dir=output.parent))
    try:
        document, source_result = _read_source(
            source, format_id, suffix, directory, writer_snapshot, _campaign_source,
        )
        if document is None:
            candidates = {
                role: {"status": "blocked", "reason": "source was not decoded", "elapsed_ns": 0}
                for role in ROLES
            }
        else:
            reconstruction = _candidate(
                document, None, locators["reconstruction"], module_name, directory
            )
            edited = _candidate(
                document, edit, locators["edited"], module_name, directory,
                reconstruction.get("artifact", {}).get("sha256"),
            )
            candidates = {"reconstruction": reconstruction, "edited": edited}
        if _campaign_source is not None:
            _campaign_source.verify_document(source)
        elif checkout != _checkout_identity(root, module_name):
            raise ValueError("SDK or pipeline sources changed during the round trip, retry against a stable checkout")
        identity = _identity(checkout, application, source_result, candidates, edit, locators)
        complete_candidates = all(candidates[role]["status"] == "awaiting_native" for role in ROLES)
        result = {
            **identity,
            "run_fingerprint": digest(canonical_json(identity)),
            "status": "awaiting_native" if complete_candidates else "incomplete",
            "source": source_result,
            **candidates,
            "timings": {
                "decode_ns": source_result["elapsed_ns"],
                "generation_ns": sum(candidates[role]["elapsed_ns"] for role in ROLES),
            },
            "models_used": False,
            **({"source_decode_mode": "campaign_reuse"} if writer_snapshot is not None else {}),
            "vendor_loadable": False,
            "application_usable": False,
            "elapsed_ns": perf_counter_ns() - started,
        }
        write_artifact(directory, "manifest.json", canonical_json(result))
        sync_directory(directory)
        exclusive_rename(directory, output)
        sync_directory(output.parent)
        return result
    finally:
        if exists(directory):
            shutil.rmtree(directory)
