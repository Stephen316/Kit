from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import nullcontext
from multiprocessing import get_context
from pathlib import Path
from queue import Empty, SimpleQueue
from threading import Event
from time import monotonic

from EncoderRoundTrip.DesktopAuthors import build_controls, completed_jobs
from EncoderRoundTrip.Pipeline import ROLES, run_round_trip
from NativeAcceptance.Records import FileHash, WriteJson


class WriterTrialRejected(ValueError):
    pass


def generate_candidate(root, source, output, depth, writer_snapshot=None, *, campaign_source=None):
    result = run_round_trip(
        root, source, output, "solidworks", {"dimension": "depth", "value_mm": depth},
        writer_snapshot=writer_snapshot, _campaign_source=campaign_source,
    )
    if result["status"] != "awaiting_native":
        message = f"writer did not generate both candidates for {output.parent.name}"
        edited = result["edited"]
        if (
            result["source"]["status"] == "decoded" and result["reconstruction"]["status"] == "awaiting_native"
            and edited["status"] == "unsupported" and edited["stage"] in ("prepare_writer_input", "generate_candidate")
        ):
            raise WriterTrialRejected(f"{message}: {edited['reason']}")
        raise ValueError(message)
    return result


def control_names(row):
    return [f"Trial{row['trial']:03}{kind}.SLDPRT" for kind in ("Source", "Edited")]


def stage_trial(row, generated, native_paths, expected_hashes):
    names = control_names(row)
    controls = [native_paths[name] for name in names]
    candidates = [Path(row["output"]) / "Writer" / (role + ".SLDPRT") for role in ROLES]
    hashes = [expected_hashes[name] for name in names] + [generated["candidate_sha256"][role] for role in ROLES]
    ordered_paths = controls + candidates
    if any(FileHash(path) != digest for path, digest in zip(ordered_paths, hashes, strict=True)):
        raise ValueError(f"prepared input bytes changed for trial {row['trial']}")
    row["generated"] = generated
    row["prepared_hashes"] = dict(zip(ordered_paths, hashes, strict=True))
    return ordered_paths


def decode_inputs(reader, source, rel, trials, source_cache):
    started = monotonic()
    if source_cache is None:
        for row in trials:
            reader.decode([rel], Path(row["output"]) / "Decoded", batch=False)
        reader_work = {"reader_decodes": len(trials), "reader_cache_hits": 0,
                       "reader_decode_seconds": monotonic() - started}
    else:
        reader_work = source_cache.decode_trials(reader, source, rel, trials)
    return {"reader_seconds": monotonic() - started, **reader_work}


def writer_request(root, source, row):
    return root, source, Path(row["output"]) / "Writer", row["depth_mm"]


def writer_pool(width, offline_pool):
    if offline_pool is not None:
        return nullcontext(offline_pool)
    return ProcessPoolExecutor(max_workers=width, mp_context=get_context("spawn"))


def submit_writer(pool, request, writer_snapshot, offline_pool):
    if offline_pool is not None:
        return offline_pool.submit_writer(*request)
    return pool.submit(generate_candidate, *request, writer_snapshot)


def prepare_wave(
    root, source, rel, reader, trials, items, template, session, workers, author_group_size, writer_workers, wave,
    *, source_cache=None, writer_snapshot=None, offline_pool=None,
):
    if not trials or not 1 <= writer_workers <= 32:
        raise ValueError("expected a nonempty preparation batch and 1–32 writer workers")

    def author():
        started = monotonic()
        paths, records = build_controls(session, items, template, workers, author_group_size)
        WriteJson(wave / "Author.json", records[0] if len(records) == 1 else {"sessions": records})
        return paths, records, monotonic() - started

    def write():
        started = monotonic()
        requests = [writer_request(root, source, row) for row in trials]
        width = min(writer_workers, len(requests))
        generated = {}
        with writer_pool(width, offline_pool) as pool:
            def submit(executor, item):
                return submit_writer(executor, item[1], writer_snapshot, offline_pool)

            for (index, _), future in completed_jobs(pool, submit, enumerate(requests), width, None):
                generated[index] = future.result()
        generated = [generated[index] for index in range(len(requests))]
        return generated, monotonic() - started

    started = monotonic()
    with ThreadPoolExecutor(max_workers=2) as pool:
        build_job = pool.submit(author)
        write_job = pool.submit(write)
        reader_work = decode_inputs(reader, source, rel, trials, source_cache)
        native_paths, author_records, build_seconds = build_job.result()
        generations, writer_seconds = write_job.result()

    staging_started = monotonic()
    expected_hashes = {file["name"]: file["sha256"] for record in author_records for file in record["files"]}
    paths = [stage_trial(row, generated, native_paths, expected_hashes)
             for row, generated in zip(trials, generations, strict=True)]

    ended = monotonic()
    return paths, {
        **reader_work,
        "build_seconds": build_seconds,
        "writer_and_staging_seconds": writer_seconds + ended - staging_started,
        "preparation_wall_seconds": ended - started,
    }


def prepare_streamed(
    root, source, rel, reader, trials, items, template, session, workers, author_group_size, writer_workers, wave,
    *, source_cache=None, on_trial, expected_source_sha256=None, writer_snapshot=None, offline_pool=None,
    stop_event=None,
):
    if not trials or not 1 <= writer_workers <= 32:
        raise ValueError("expected a nonempty preparation batch and 1–32 writer workers")
    trial_by_name = {name: index for index, row in enumerate(trials) for name in control_names(row)}
    if len(trial_by_name) != 2 * len(trials) or trial_by_name.keys() != {item["name"] for item in items}:
        raise ValueError("expected exactly two authored controls for each trial")
    source_sha256 = FileHash(source)
    if expected_source_sha256 is not None and source_sha256 != expected_source_sha256:
        raise ValueError("writer source bytes differ from the pinned campaign input")
    events = SimpleQueue()
    stopped = Event() if stop_event is None else stop_event
    capacity = getattr(session, "capacity", None)
    if stopped.is_set():
        raise RuntimeError("streamed desktop preparation was cancelled")

    class ScopedAuthor:
        def run(self, request):
            if stopped.is_set():
                raise RuntimeError("streamed desktop authoring was cancelled")
            guard = nullcontext() if capacity is None else capacity.cancel_on(stopped)
            with guard:
                return session.run(request)

    def author():
        started = monotonic()
        def on_group(paths, record):
            events.put(("authored", paths, record))

        _, records = build_controls(
            ScopedAuthor(), items, template, workers, author_group_size, on_group=on_group, stopped=stopped
        )
        if not stopped.is_set():
            WriteJson(wave / "Author.json", records[0] if len(records) == 1 else {"sessions": records})
        return monotonic() - started

    def write():
        started = monotonic()
        width = min(writer_workers, len(trials))

        def submit(pool, request):
            return submit_writer(pool, writer_request(root, source, request[1]), writer_snapshot, offline_pool)

        with writer_pool(width, offline_pool) as pool:
            for (index, _), job in completed_jobs(pool, submit, enumerate(trials), width, stopped):
                events.put(("generated", index, job))
        return monotonic() - started

    def submit_phase(pool, name, operation, *args):
        job = pool.submit(operation, *args)
        job.add_done_callback(lambda completed: events.put((name, completed)))

    started = monotonic()
    paths = [None] * len(trials)
    native_paths = {}
    expected_hashes = {}
    generations = {}
    resolved = set()
    staging_seconds = 0.0

    def finish(index, error=None):
        nonlocal staging_seconds
        if index in resolved:
            return
        row = trials[index]
        if error is None:
            if index not in generations or any(name not in native_paths for name in control_names(row)):
                return
            staging_started = monotonic()
            generated = generations.pop(index)
            if generated["source_sha256"] != source_sha256:
                raise ValueError(f"writer source bytes changed for trial {row['trial']}")
            paths[index] = stage_trial(row, generated, native_paths, expected_hashes)
            staging_seconds += monotonic() - staging_started
        resolved.add(index)
        on_trial(index, paths[index], error)

    with ThreadPoolExecutor(max_workers=3) as pool:
        try:
            submit_phase(pool, "built", author)
            submit_phase(pool, "written", write)
            submit_phase(pool, "decoded", decode_inputs, reader, source, rel, trials, source_cache)
            completed = {}
            while len(completed) < 3:
                if stopped.is_set():
                    raise RuntimeError("streamed desktop preparation was cancelled")
                try:
                    kind, *args = events.get(timeout=0.1)
                except Empty:
                    continue
                if kind == "authored":
                    authored, record = args
                    native_paths.update(authored)
                    expected_hashes.update({file["name"]: file["sha256"] for file in record["files"]})
                    for index in dict.fromkeys(trial_by_name[name] for name in authored):
                        finish(index)
                elif kind == "generated":
                    index, job = args
                    if index not in resolved:
                        try:
                            generations[index] = job.result()
                        except WriterTrialRejected as error:
                            finish(index, error)
                        else:
                            finish(index)
                else:
                    completed[kind] = args[0].result()
        except BaseException:
            if capacity is None:
                stopped.set()
            else:
                capacity.cancel_admissions(stopped)
            if offline_pool is not None:
                offline_pool.cancel_generation()
            raise

    if len(resolved) != len(trials):
        raise RuntimeError("preparation did not resolve every trial")
    if FileHash(source) != source_sha256:
        raise ValueError("writer source bytes changed during streamed preparation")
    return paths, {
        **completed["decoded"],
        "build_seconds": completed["built"],
        "writer_and_staging_seconds": completed["written"] + staging_seconds,
        "preparation_wall_seconds": monotonic() - started,
    }
