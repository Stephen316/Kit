from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import closing, nullcontext
import hashlib
import json
import math
from statistics import median
from threading import Event
from pathlib import Path, PureWindowsPath
import subprocess
import sys
import time

from ApplicationWorkers.SolidWorksAvailability import HoldMutex, IsSolidWorksRunning, OracleMutex
from EncoderRoundTrip.CampaignOfflinePool import CampaignOfflinePool
from EncoderRoundTrip.DesktopSession import DesktopSession
from EncoderRoundTrip.DesktopReopens import prepare_reopens
from EncoderRoundTrip.Artifacts import write_artifact
from EncoderRoundTrip.Pipeline import ROLES, _checkout_identity
from EncoderRoundTrip.Source import decode_document
from EncoderRoundTrip.DesktopPreparation import prepare_streamed, prepare_wave
from EncoderRoundTrip.DesktopSourceCache import SourceDecodeCache
from EncoderRoundTrip.DesktopReceipts import ReceiptReplayError, attach_desktop_receipts
from EncoderRoundTrip.Solidworks import reconstruct
from NativeAcceptance.DesktopCaseRejected import DesktopCaseRejected
from NativeAcceptance.Records import FileHash, ReadBytes, ReadJson, WriteJson
from NativeAcceptance.VerifyBatch import VerifyBatch
from SolidworksReadClient import SolidworksReadClient
from convert import open_document


def pinned_blob(root, revision, path, data):
    rel = path.relative_to(root).as_posix()
    blob = subprocess.check_output(
        ["git", "--no-replace-objects", "rev-parse", revision + ":" + rel], cwd=root, text=True, timeout=15
    ).strip()
    if (
        subprocess.check_output(["git", "hash-object", "--stdin"], cwd=root, input=data, timeout=15)
        .decode()
        .strip()
        != blob
    ):
        raise ValueError(f"benchmark input differs from its pinned Git blob: {rel}")
    return blob


def source_plan(root, source, out, *, cache_writer=False):
    rel = source.relative_to(root).as_posix()
    data = ReadBytes(source)
    digest = hashlib.sha256(data).hexdigest()
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True, timeout=15).strip()
    blob = pinned_blob(root, rev, source, data)
    manifest_path = source.parent / "manifest.json"
    manifest_data = ReadBytes(manifest_path, 16 * 1024 * 1024)
    pinned_blob(root, rev, manifest_path, manifest_data)
    manifest = json.loads(manifest_data)
    if (
        source.stem not in ROLES
        or manifest.get("application") != "solidworks"
        or manifest.get("candidate_sha256", {}).get(source.stem) != digest
    ):
        raise ValueError(
            "benchmark expects a pinned SOLIDWORKS round-trip candidate with its writer manifest"
        )
    WriteJson(
        out / "Corpus.json",
        {
            "manifest_version": 1,
            "source_revision": rev,
            "assets": [
                {
                    "kind": "native",
                    "format": "sldprt",
                    "path": rel,
                    "git_blob": blob,
                    "size_bytes": len(data),
                    "sha256": digest,
                    "prefix_hex": data[:16].hex(),
                    "split": "discovery",
                    "producer": "kit",
                    "capture_authorship": "kit_generated",
                }
            ],
        },
    )
    snapshot = None
    if cache_writer:
        module = "EncoderRoundTrip.Solidworks"
        checkout = _checkout_identity(root, module)
        decoded, neutral, comparison = decode_document(data, "solidworks.sldprt")
        if _checkout_identity(root, module) != checkout or checkout["sdk_revision"] != rev:
            raise ValueError("checkout changed during the campaign writer decode")
        saved = write_artifact(out, "WriterSource.json", neutral)
        snapshot = {
            "path": out / saved["path"], "neutral_sha256": saved["sha256"],
            "source_sha256": digest, "comparison_only_archive": comparison, "checkout": checkout,
        }
    else:
        decoded = open_document(data, source_format="solidworks.sldprt", strict=True)
    doc = reconstruct(decoded, str(out / "Source.SLDPRT"))
    (sketch,) = doc.sketches
    (loop,) = sketch.closed_profile_entity_ids
    entities = {e.id: e for e in sketch.entities}
    points = [[entities[k].geometry.start.x / 1000, entities[k].geometry.start.y / 1000] for k in loop]
    return rel, points, doc.feature_timeline[0].definition.length.value, digest, snapshot


def measurement_record(wave, reference, expected_name):
    evidence = wave / expected_name
    if reference["path"] != evidence.relative_to(wave).as_posix():
        raise ValueError(f"unexpected native measurement evidence path: {reference['path']}")
    encoded = ReadBytes(evidence, 16 * 1024 * 1024)
    if hashlib.sha256(encoded).hexdigest() != reference["sha256"]:
        raise ValueError(f"native measurement evidence changed: {reference['path']}")
    return json.loads(encoded)


def finalization_evidence(trials, report, wave):
    evidence = report["evidence_directory"]
    if PureWindowsPath(evidence).name != evidence or evidence in ("", ".", ".."):
        raise ValueError("native measurement evidence directory must be a local directory")
    controls = {
        key: measurement_record(wave, report["controls"][key], f"{evidence}/control-{key}.json")
        for key in ("before", "after")
    }
    observations = {}
    for index, trial in enumerate(trials):
        if "preparation_failure" in trial:
            continue
        indexes = range(index, len(report["cases"]), len(trials))
        for idx, (source, digest) in zip(indexes, trial["prepared_hashes"].items(), strict=True):
            case = report["cases"][idx]
            if case["path"] != str(source.relative_to(wave.parent)) or case["source_sha256"] != digest:
                raise ValueError(f"native result does not bind canonical case {idx}")
            if "evidence" not in case:
                continue
            detail = measurement_record(wave, case["evidence"], f"{evidence}/case-{idx}-detail.json")
            fields = ("path", "source_sha256", "measurement_status", "status", "full_semantics_verified")
            if any(detail[key] != case[key] for key in fields):
                raise ValueError(f"native case evidence does not bind canonical case {idx}")
            if "measurement" in detail:
                name = f"{evidence}/case-{idx}-measurement.json"
                obs = measurement_record(wave, detail["measurement"], name)
                if obs["source_sha256"] != digest:
                    raise ValueError(f"native measurement does not bind canonical case {idx}")
                observations[idx] = (detail["measurement"], name)
            elif case["measurement_status"] == "passed":
                raise ValueError(f"passing native case has no measurement evidence: {idx}")
    return observations, controls


def complete_trial(trial, wave, observations, controls, indexes, points, original, *, offline_pool=None):
    from ObserveEncoderRoundTrip import expected_profile

    written = trial["generated"]
    directory = Path(trial["output"])
    checks = []
    candidates = {}
    for role, idx, depth in zip(
        ("native", "native_edit", *ROLES),
        indexes,
        (original, trial["depth_mm"], original, trial["depth_mm"]),
        strict=True,
    ):
        obs = measurement_record(wave, *observations[idx])
        bodies = obs["rebuilt"]["bodies"]
        pred = expected_profile(points, depth / 1000)
        expected = {
            "volume_mm3": pred["volume_m3"] * 1e9,
            "center_mm": [v * 1000 for v in pred["centre_of_mass_m"]],
            **{k: pred[k] for k in ("faces", "edges", "vertices")},
        }
        measured = [{k: body[k] for k in expected} for body in bodies]
        geometry_matches = len(measured) == 1
        if geometry_matches:
            body = measured[0]
            geometry_matches = (
                math.isclose(body["volume_mm3"], expected["volume_mm3"], rel_tol=1e-9, abs_tol=1e-6)
                and len(body["center_mm"]) == len(expected["center_mm"])
                and all(
                    math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6)
                    for a, b in zip(body["center_mm"], expected["center_mm"], strict=True)
                )
                and all(body[k] == expected[k] for k in ("faces", "edges", "vertices"))
            )
        checks.append(
            {
                "role": role,
                "case": idx,
                "matched": geometry_matches,
                "expected": expected,
                "measured_bodies": measured,
            }
        )
        if role in ROLES:
            candidates[role] = obs
    WriteJson(directory / "IndependentChecks.json", checks)
    passed = all(check["matched"] for check in checks)
    if passed:
        for role, obs in candidates.items():
            path = directory / (role + "-measurement.json")
            receipt = {
                k: written[k] for k in ("application", "sdk_revision", "source_sha256", "run_fingerprint")
            }
            WriteJson(
                path,
                {
                    **receipt,
                    "schema": 1,
                    "role": role,
                    "candidate_sha256": written["candidate_sha256"][role],
                    "candidate": obs,
                    "controls": controls,
                },
            )
        attach_desktop_receipts(directory, offline_pool=offline_pool)
    return passed


def finalize_trials(trials, report, wave, points, original, *, began, verify_seconds, eligible, workers, offline_pool=None):
    observations, controls = finalization_evidence(trials, report, wave) if eligible else ({}, {})

    def finalize(item):
        index, trial = item
        outcome = {"status": "incomplete"}
        if "preparation_failure" in trial:
            outcome = {"status": "failed", "preparation_failure": trial["preparation_failure"]}
        elif eligible:
            try:
                indexes = range(index, len(trials) * (2 + len(ROLES)), len(trials))
                cases = [report["cases"][case_index] for case_index in indexes]
                if all("evidence" in case for case in cases):
                    passed = all(
                        case["measurement_status"] == "passed" and case["status"] == "passed"
                        and case["full_semantics_verified"] is True
                        for case in cases
                    )
                    if passed:
                        passed = complete_trial(trial, wave, observations, controls, indexes, points, original,
                                                offline_pool=offline_pool)
                    outcome["status"] = "passed" if passed else "failed"
            except ReceiptReplayError as error:
                outcome = {"status": "failed", "receipt_failure": str(error)}
            except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
                outcome = {"status": "failed", "finalization_failure": f"{type(error).__name__}: {error}"}
        return {
            "trial": trial["trial"], "depth_mm": trial["depth_mm"], "verification_seconds": verify_seconds,
            **({"local_trial": trial["local_trial"]} if "local_trial" in trial else {}),
            "total_seconds": time.monotonic() - began, "completed_at_epoch_seconds": time.time(),
            "batch": wave.name, **outcome,
        }

    indexed = sorted(enumerate(trials), key=lambda item: item[1]["trial"])
    if not eligible or workers == 1:
        return list(map(finalize, indexed))
    with ThreadPoolExecutor(max_workers=min(workers, len(indexed))) as pool:
        return list(pool.map(finalize, indexed))


def campaign_timings(summary):
    trials = [r for r in summary["trials"] if r["status"] != "incomplete"]
    waves = [w for w in summary["waves"] if w.get("verification_complete", True)]
    passed_times = [trial["campaign_elapsed_seconds"] for trial in trials if trial["status"] == "passed"]
    reopened_times = [
        row["campaign_elapsed_seconds"]
        for wave in summary["waves"] for row in wave.get("provisional_native_reopens", [])
    ]
    elapsed = summary["elapsed_seconds"]
    return {
        "attempted_trials": len(summary["trials"]),
        "completed_trials": len(trials),
        "passed_trials": len(passed_times),
        "verified_trials_per_hour": 3600 * len(passed_times) / elapsed if elapsed > 0 else None,
        "first_provisional_native_reopen_seconds": min(reopened_times, default=None),
        "first_passed_trial_seconds": min(passed_times, default=None),
        "slowest_passed_trial_seconds": max(passed_times, default=None),
        "median_trial_seconds": (
            {
                name: median(trial[name] for trial in trials)
                for name in ("verification_seconds", "total_seconds")
            }
            if trials
            else {}
        ),
        "median_batch_stage_seconds": (
            {name: median(wave[name] for wave in waves) for name in waves[0] if name.endswith("_seconds")}
            if waves
            else {}
        ),
        "median_batch_seconds_per_trial": (
            {
                name: median(wave[name] / wave["trials"] for wave in waves)
                for name in ("verification_seconds", "total_seconds")
            }
            if waves
            else {}
        ),
    }


def ready_sample(output, path, digest):
    return {
        "path": str(path.relative_to(output)),
        "sha256": digest,
        "source_path": path,
        "load": lambda: ReadBytes(path),
    }


def verify_wave(root, output, wave, session, trials, prepare, prepare_cases, schedule, *, required_build=None):
    preparation = {}
    stop_event = Event()

    def measure_stock(*args, **kwargs):
        with closing(session.measure(*args, **kwargs)) as measured:
            folder, result = next(measured)
            if result["build"] != required_build:
                raise ValueError("stock control build differs from the original desktop campaign")
            yield folder, result

    def run_verification(samples, case_preparation):
        started = time.monotonic()
        report = VerifyBatch(
            root, "solidworks", samples, wave / "NativeVerification.json",
            local_only=True, local_measure=session.measure if required_build is None else measure_stock,
            prepare_cases=case_preparation,
            partial_desktop_cases=True, overlap_closing_control=True,
        )
        return report, started, time.monotonic()

    roles = ("native", "native_edit", *ROLES)
    if schedule == "wave" and required_build is None:
        paths, timings = prepare(prepare_wave)
        samples = [
            {**ready_sample(output, path, trial["prepared_hashes"][path]), "trial_index": index, "role": role}
            for role, role_group in zip(roles, zip(*paths, strict=True), strict=True)
            for index, (path, trial) in enumerate(zip(role_group, trials, strict=True))
        ]
        report, started, ended = run_verification(samples, prepare_cases)
        return report, timings, started, ended, len(samples)

    readiness = [[Future() for _ in roles] for _ in trials]
    publication = [None] * len(trials)
    samples = []
    for role, futures in zip(roles, zip(*readiness, strict=True), strict=True):
        for index, (trial, ready) in enumerate(zip(trials, futures, strict=True)):
            samples.append({
                "path": f"Trial{trial['trial']:03}/{role}.SLDPRT",
                "source_ready": ready,
                "load": lambda ready=ready: ready.result()["load"](),
                "trial_index": index,
                "role": role,
            })

    def publish(index, paths, error, *, global_failure=False):
        trial = trials[index]
        futures = readiness[index]
        if any(future.done() for future in futures):
            raise RuntimeError(f"duplicate preparation result for trial {trial['trial']}")
        if error is not None:
            reason = f"{type(error).__name__}: {error}"[:2048]
            if not global_failure:
                trial["preparation_failure"] = reason
            for future in futures:
                # Set independent exception objects because result() adds a traceback.
                future.set_exception(DesktopCaseRejected(reason, stage="preparation"))
        else:
            prepared = [
                {**ready_sample(output, path, trial["prepared_hashes"][path]),
                 "trial_index": index, "role": role}
                for path, role in zip(paths, roles, strict=True)
            ]
            publication[index] = {"trial": trial["trial"], "prepared_at_epoch_seconds": time.time()}
            for future, sample in zip(futures, prepared, strict=True):
                future.set_result(sample)

    def producer():
        preparation["started"] = time.monotonic()
        preparation["started_epoch"] = time.time()
        error = RuntimeError("streamed producer exited without publishing every trial")
        try:
            if schedule == "wave":
                paths, timings = prepare(prepare_wave)
                for index, trial_paths in enumerate(paths):
                    publish(index, trial_paths, None)
            else:
                _, timings = prepare(prepare_streamed, on_trial=publish, stop_event=stop_event)
            if any(not futures[0].done() for futures in readiness):
                raise error
            preparation["timings"] = timings
        except BaseException as failure:
            error = failure
            raise
        finally:
            for index, futures in enumerate(readiness):
                if not futures[0].done():
                    publish(index, None, error, global_failure=True)
            preparation["ended"] = time.monotonic()
            preparation["ended_epoch"] = time.time()

    def streamed_cases(inputs, *, on_native_complete=None):
        # VerifyBatch starts this callback only after its healthy before control.
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="desktop-preparation") as pool:
            job = pool.submit(producer)
            try:
                if schedule == "wave":
                    job.result()
                case_measures = prepare_cases(inputs, on_native_complete=on_native_complete)
                job.result()
                return case_measures
            except BaseException:
                if session.capacity is not None:
                    session.capacity.cancel_admissions(stop_event)
                else:
                    stop_event.set()
                raise

    report, started, ended = run_verification(samples, streamed_cases)
    overlap = max(
        0.0, min(ended, preparation.get("ended", ended)) - max(started, preparation.get("started", ended))
    )
    timings = {
        **preparation.get("timings", {}),
        "preparation_verification_overlap_seconds": overlap,
        "preparation_timeline": {
            "started_at_epoch_seconds": preparation.get("started_epoch"),
            "finished_at_epoch_seconds": preparation.get("ended_epoch"),
            "ready": [entry for entry in publication if entry is not None],
        },
    }
    return report, timings, started, ended, len(samples)


def run_batch(
    root,
    source,
    output,
    depths,
    template,
    batch_size,
    workers,
    attempts,
    launch_offset=6.0,
    keep_ready=True,
    author_group_size=None,
    editor_group_size=None,
    reopen_group_size=None,
    writer_workers=None,
    comparison_workers=None,
    *,
    builder_workers=None,
    native_schedule="phased",
    source_cache_mode="on",
    preparation_schedule="wave",
    record_recovery=False,
    retry_from=None,
    retry_sha256=None,
):
    if native_schedule not in ("staggered", "phased"):
        raise ValueError("native schedule must be staggered or phased")
    if source_cache_mode not in ("on", "off"):
        raise ValueError("source cache must be on or off")
    if preparation_schedule not in ("wave", "streamed"):
        raise ValueError("preparation schedule must be wave or streamed")
    if builder_workers is not None and not 1 <= builder_workers <= 32:
        raise ValueError("--builder-workers must be between 1 and 32")
    if (retry_from is None) != (retry_sha256 is None):
        raise ValueError("desktop retry requires both the original campaign and its BatchResult SHA-256")
    if retry_from is not None and (depths or record_recovery):
        raise ValueError("desktop retry selects its own depths and uses its original campaign ledger")
    start = time.monotonic()
    retry_plan = None
    if retry_from is not None:
        from EncoderRoundTrip.DesktopRecovery import plan_desktop_recovery

        template = template.resolve(strict=True)
        source = source.resolve(strict=True)
        output = output.resolve()
        retry_from = Path(retry_from).resolve(strict=True)
        if output.is_relative_to(retry_from) or retry_from.is_relative_to(output):
            raise ValueError("desktop retry output must be disjoint from the original campaign")
        retry_plan = plan_desktop_recovery(root, retry_from, source, template, retry_sha256)
        if not retry_plan["retry_trials"]:
            raise ValueError("no desktop trials have a proven transient failure")
        depths = [item["depth_mm"] for item in retry_plan["retry_trials"]]
        trial_numbers = [item["trial"] for item in retry_plan["retry_trials"]]
    else:
        depths = list(depths or ())
        trial_numbers = list(range(1, len(depths) + 1))
    batch_size = min(len(depths), 64) if batch_size is None else batch_size
    workers = min(32, max(2, batch_size)) if workers is None else workers
    if not (1 <= len(depths) <= 128 and 1 <= batch_size <= 64 and 1 <= workers <= 32 and 1 <= attempts <= 3):
        raise ValueError("expected 1–128 trials, 1–64 per batch, 1–32 workers and 1–3 attempts")
    builder_width = workers if builder_workers is None else min(builder_workers, workers)
    author_group_size = (
        (4 if batch_size <= 2 else min(32, 2 * math.ceil(min(len(depths), batch_size) / workers)))
        if author_group_size is None
        else author_group_size
    )
    if editor_group_size is None:
        editor_group_size = (
            1 if batch_size <= 2 else min(16, max(2, math.ceil(min(len(depths), batch_size) * 4 / workers)))
        )
    reopen_group_size = max(4, editor_group_size) if reopen_group_size is None else reopen_group_size
    if writer_workers is None:
        writer_workers = 1 if batch_size <= 2 else 32
    if comparison_workers is None:
        comparison_workers = 1 if batch_size <= 2 else 32
    if (
        not all(1 <= n <= 32 for n in (author_group_size, editor_group_size, reopen_group_size))
        or not 1 <= writer_workers <= 32
        or not 1 <= comparison_workers <= 32
    ):
        raise ValueError(
            "expected 1–32 files per native instance, 1–32 writer workers and 1–32 comparison workers"
        )
    if not all(math.isfinite(v) and v > 0 for v in depths):
        raise ValueError("depths must be finite and positive")
    if not math.isfinite(launch_offset) or not 0 <= launch_offset <= 60:
        raise ValueError("launch offset must be between zero and sixty seconds")
    if sys.platform != "win32":
        raise ValueError("desktop batches require a licensed Windows SOLIDWORKS host")
    tooling = str(root / "re/tooling/sw2026")
    if tooling not in sys.path:
        sys.path.insert(0, tooling)
    if retry_plan is None:
        template = template.resolve(strict=True)
        source = source.resolve(strict=True)
        output = output.resolve()
    if record_recovery:
        from EncoderRoundTrip.DesktopRecovery import begin_recovery_wave, seal_recovery_wave

    with HoldMutex(OracleMutex) as held:
        if not held or IsSolidWorksRunning():
            raise ValueError("desktop already has a SOLIDWORKS owner")
        output.mkdir(parents=True, exist_ok=False)
        rel, points, original, source_sha256, writer_snapshot = source_plan(
            root, source, output, cache_writer=source_cache_mode == "on",
        )
        corpus_sha256 = FileHash(output / "Corpus.json")
        if retry_plan is not None and (
            source_sha256 != retry_plan["source_sha256"]
            or ReadJson(output / "Corpus.json")["source_revision"] != retry_plan["source_revision"]
            or FileHash(template) != retry_plan["template_sha256"]
            or corpus_sha256 != retry_plan["corpus_sha256"]
        ):
            raise ValueError("desktop retry source, template or SDK revision differs from its plan")
        from EncoderRoundTrip.DesktopCapacity import DesktopCapacity

        capacity = DesktopCapacity(output, workers)
        session = DesktopSession(output, attempts, launch_offset, keep_ready, capacity=capacity)
        summary = {
            "status": "running",
            "workers": workers,
            "builder_workers": builder_width,
            "builder_workers_requested": builder_workers,
            "files_per_builder": author_group_size,
            "files_per_editor": editor_group_size,
            "files_per_reopen": reopen_group_size,
            "writer_workers": writer_workers,
            "comparison_workers": comparison_workers,
            "native_schedule": native_schedule,
            "preparation_schedule": preparation_schedule,
            "source_cache": source_cache_mode,
            "requested_trials": len(depths),
            "launch_offset_seconds": launch_offset,
            "keep_ready": keep_ready,
            "batch_size": batch_size,
            "trials": [],
            "waves": [],
        }
        if retry_plan is not None:
            summary["retry"] = {"original_campaign": str(retry_from), **retry_plan}
        if record_recovery:
            summary["record_recovery"] = True
        WriteJson(output / "BatchResult.json", summary)
        offline_pool = (
            CampaignOfflinePool(root, source, writer_snapshot,
                                writer_workers=min(writer_workers, batch_size),
                                replay_workers=min(comparison_workers, batch_size))
            if writer_snapshot is not None else nullcontext()
        )
        try:
            with capacity, session, SolidworksReadClient(root, manifest=output / "Corpus.json") as reader, offline_pool as offline:
                cached_source = SourceDecodeCache(reader, source, rel) if source_cache_mode == "on" else None
                for offset in range(0, len(depths), batch_size):
                    wave = output / f"Batch{offset//batch_size+1:03}"
                    wave.mkdir()
                    began = time.monotonic()
                    trials = []
                    items = []
                    stop = offset + batch_size
                    for local, (j, depth) in enumerate(
                        zip(trial_numbers[offset:stop], depths[offset:stop], strict=True), offset + 1,
                    ):
                        directory = output / f"Trial{j:03}"
                        directory.mkdir()
                        row = {"trial": j, "depth_mm": depth, "output": str(directory)}
                        if retry_plan is not None:
                            row["local_trial"] = local
                        trials.append(row)
                        for label, value in (("Source", original), ("Edited", depth)):
                            items.append(
                                {
                                    "name": f"Trial{j:03}{label}.SLDPRT",
                                    "depth_m": value / 1000,
                                    "points": points,
                                }
                            )
                    def prepare(run_preparation, **kwargs):
                        if FileHash(source) != source_sha256 or FileHash(output / "Corpus.json") != corpus_sha256:
                            raise ValueError("writer source bytes differ from the pinned campaign input")
                        if run_preparation is prepare_streamed:
                            kwargs["expected_source_sha256"] = source_sha256
                        return run_preparation(
                            root, source, rel, reader, trials, items, template, session, builder_width,
                            author_group_size, capacity.offline_width(len(trials), writer_workers), wave,
                            source_cache=cached_source, writer_snapshot=writer_snapshot, offline_pool=offline, **kwargs,
                        )

                    provisional = {}

                    def trial_reopened(index):
                        trial = trials[index]
                        elapsed = time.monotonic() - start
                        record = {
                            "trial": trial["trial"],
                            "status": "provisional_native_reopens_complete",
                            "campaign_elapsed_seconds": elapsed,
                        }
                        WriteJson(Path(trial["output"]) / "NativeReopensProvisional.json", record)
                        provisional[trial["trial"]] = record

                    def prepare_cases(inputs, *, on_native_complete=None):
                        return prepare_reopens(
                            session,
                            inputs,
                            workers,
                            reopen_group_size,
                            editor_group_size,
                            comparison_workers,
                            comparison_capacity=lambda ready: capacity.offline_width(ready, comparison_workers),
                            schedule=native_schedule,
                            on_trial_reopened=trial_reopened, on_native_complete=on_native_complete,
                        )

                    ledger = (
                        begin_recovery_wave(root, output, wave, trials, template)
                        if record_recovery else None
                    )
                    if ledger is not None:
                        session.attempt_ledger = ledger
                    try:
                        report, timings, verify_start, verify_end, case_count = verify_wave(
                            root, output, wave, session, trials, prepare, prepare_cases, preparation_schedule,
                            required_build=retry_plan["original_application_build"] if retry_plan else None,
                        )
                    finally:
                        if ledger is not None:
                            session.attempt_ledger = None
                    verify_s = verify_end - verify_start
                    if FileHash(source) != source_sha256 or FileHash(output / "Corpus.json") != corpus_sha256 or any(
                        trial["generated"]["source_sha256"] != source_sha256
                        for trial in trials if "generated" in trial
                    ):
                        raise ValueError("writer source bytes differ from the pinned campaign input")
                    if retry_plan is not None and plan_desktop_recovery(
                        root, retry_from, source, template, retry_sha256,
                    ) != retry_plan:
                        raise ValueError("desktop retry inputs changed after planning")
                    if not report.get("controls_healthy") or not report.get("sources_unchanged"):
                        raise ValueError(
                            "unhealthy verification controls or source drift: "
                            + str(wave / "NativeVerification.json")
                        )
                    eligible = (
                        not report.get("error")
                        and len(report["cases"]) == case_count
                    )
                    complete = eligible and all(
                        "evidence" in case and case["measurement_status"] == "passed"
                        for case in report["cases"]
                    )
                    finalization_workers = capacity.offline_width(len(trials), comparison_workers) if eligible else 1
                    if offline is not None:
                        offline.check_epoch()
                    outcomes = finalize_trials(
                        trials, report, wave,
                        points, original, began=began, verify_seconds=verify_s,
                        eligible=eligible, workers=finalization_workers, offline_pool=offline,
                    )
                    for outcome in outcomes:
                        outcome["campaign_elapsed_seconds"] = began - start + outcome["total_seconds"]
                    summary["trials"].extend(outcomes)
                    summary["waves"].append(
                        {
                            "trials": len(trials),
                            "verification_complete": complete,
                            "provisional_native_reopens": list(provisional.values()),
                            **({"recovery": seal_recovery_wave(output, wave, outcomes)} if record_recovery else {}),
                            **({"verification_error": report["error"]} if report.get("error") else {}),
                            "finalization_workers": finalization_workers,
                            **timings,
                            "checks_and_receipts_seconds": time.monotonic() - verify_end,
                            "verification_seconds": verify_s,
                            "total_seconds": time.monotonic() - began,
                        }
                    )
                    WriteJson(output / "BatchResult.json", summary)
                if offline is not None:
                    offline.check_epoch()
            summary["status"] = (
                "passed" if all(t["status"] == "passed" for t in summary["trials"]) else "failed"
            )
        except KeyboardInterrupt:
            summary.update(status="failed", error="desktop campaign interrupted before completion")
            raise
        except Exception as error:
            summary.update(status="failed", error=str(error))
            raise
        finally:
            summary["elapsed_seconds"] = time.monotonic() - start
            summary["timing_summary"] = campaign_timings(summary)
            summary["capacity"] = capacity.summary
            if writer_snapshot is not None:
                summary["offline_pipeline"] = offline_pool.telemetry()
            WriteJson(output / "BatchResult.json", summary)
    return summary
