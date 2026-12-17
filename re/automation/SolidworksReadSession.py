import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from time import perf_counter


MAX_LINE_BYTES = 8 * 1024 * 1024
REQUEST_ERRORS = (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError)


class ReaderStateDrift(ValueError):
    pass


class ReaderSession:
    def __init__(self, root, snapshot, load_reader):
        self.snapshot = snapshot
        self.state = snapshot()
        started = perf_counter()
        self.read = load_reader(root)
        self.init_seconds = perf_counter() - started
        self.reader_initializations = 1
        self.check()

    def check(self):
        try:
            state = self.snapshot()
        except (OSError, subprocess.SubprocessError) as error:
            raise ReaderStateDrift("cannot verify the resident SDK source identity") from error
        if state != self.state:
            raise ReaderStateDrift("resident SDK or reader source changed; restart against a stable checkout")
        return state


def bounded_text(value, label, limit):
    if type(value) is not str or not 1 <= len(value) <= limit or "\x00" in value:
        raise ValueError(f"{label} must contain 1–{limit} characters without NUL")
    return value


def request_id(request):
    value = request.get("id")
    if type(value) is int and -(2**53 - 1) <= value <= 2**53 - 1:
        return value
    return bounded_text(value, "id", 128)


def parse_request(request, default_manifest, default_config):
    if set(request) - {"id", "asset_paths", "output", "manifest", "configuration", "batch"}:
        raise ValueError("request contains unsupported fields")
    assets = request.get("asset_paths")
    if not isinstance(assets, list) or not 1 <= len(assets) <= 1000:
        raise ValueError("asset_paths must contain 1–1000 paths")
    assets = [bounded_text(path, "asset path", 4096) for path in assets]
    batch = request.get("batch", True)
    if type(batch) is not bool or not batch and len(assets) != 1:
        raise ValueError("batch must be a boolean and a single request must have exactly one asset")
    manifest = default_manifest
    if "manifest" in request:
        manifest = Path(bounded_text(request["manifest"], "manifest", 4096))
    config = request.get("configuration", default_config)
    if config is not None:
        config = bounded_text(config, "configuration", 256)
    output = Path(bounded_text(request.get("output"), "output", 4096))
    return manifest, assets, config, output, batch


def run_session(root, manifest, config, snapshot, load_reader, decode_assets, *, inference_root=None):
    session = ReaderSession(root, snapshot, load_reader)
    source_files, _, revision = session.state
    digest = hashlib.sha256(json.dumps(source_files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    process = {"pid": os.getpid(), "reader_initializations": session.reader_initializations}

    def respond(**frame):
        print(json.dumps({**process, **frame}, sort_keys=True, allow_nan=False), flush=True)

    respond(
        status="ready", protocol=1, sdk_revision=revision, sdk_sources_sha256=digest,
        reader_state_sha256=hashlib.sha256(json.dumps(session.state, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        init_seconds=session.init_seconds,
    )
    while True:
        line = sys.stdin.buffer.readline(MAX_LINE_BYTES + 1)
        if not line:
            return 0
        if len(line) > MAX_LINE_BYTES:
            respond(id=None, status="error", error="request exceeds 8 MiB", portable_complete=False, fatal=True)
            return 1
        identity = None
        try:
            request = json.loads(line.decode("utf-8"))
            if not isinstance(request, dict):
                raise ValueError("request must be a JSON object")
            identity = request_id(request)
            if "inference_session" in request:
                if inference_root is None or set(request) != {"id", "inference_session"}:
                    raise ValueError("inference requests require an explicitly owned supervisor scope")
                from CatalogueReader.Execute import execute_session

                result = execute_session(root, inference_root, request["inference_session"], session, identity)
            else:
                request_manifest, assets, configuration, output, batch = parse_request(request, manifest, config)
                result = decode_assets(
                    root, request_manifest, assets, configuration, output, batch=batch, session=session
                )
        except REQUEST_ERRORS as error:
            if not isinstance(error, ReaderStateDrift):
                try:
                    session.check()
                except ReaderStateDrift as drift:
                    error = drift
            fatal = isinstance(error, ReaderStateDrift)
            respond(id=identity, status="error", error=str(error)[:2048], portable_complete=False, fatal=fatal)
            if fatal:
                return 1
        else:
            respond(id=identity, status="ok", result=result)
