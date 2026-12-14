from collections import Counter, defaultdict, deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import ExitStack
from dataclasses import dataclass
import hashlib
from itertools import count
from pathlib import Path
from threading import Event

from EncoderRoundTrip.DesktopComparisons import ComparisonInputRejected, ComparisonQueue, observation_key
from EncoderRoundTrip.DesktopSession import DesktopGroupFailure
from EncoderRoundTrip.NativeAdmission import MAX_VERIFIER_BURST
from NativeAcceptance.DesktopCaseRejected import DesktopCaseRejected
from NativeAcceptance.DesktopProcessIdentity import OwnedDesktopProcesses, confirmed_lifetime
from NativeAcceptance.Records import FileHash
from NativeAcceptance.VerifyBatch import CheckMeasurement, DesktopIdentity, DesktopLoadClean, ResolveDesktopSample


def group_observations(session, operation, requests, inputs):
    folder, result = session.run({"operation": operation, "items": requests}, inputs=inputs)
    if result["documents_at_stop"] != len(requests):
        raise ValueError("native group did not retain every planned document")
    shared = {
        key: result[key]
        for key in ("pid", "process_lifetime", "documents_at_stop", "document_count_basis", "documents_after")
    }
    for request, observed in zip(requests, result["observations"], strict=True):
        if (
            observed["group_source"] != request["source"]
            or observed["source_sha256"] != request["source_sha256"]
            or observed["requested_configuration"] != request.get("configuration")
        ):
            raise ValueError("native group returned a different case identity")
        yield folder, {**observed, **shared, "nonce": result["nonce"]}


@dataclass(frozen=True)
class SavedEdit:
    case_index: int
    edit_index: int
    path: Path
    digest: str
    editor_pid: int
    editor_session: str
    editor_ended: float


def saved_edits(index, folder, observation, editor_group_size):
    life = confirmed_lifetime(observation)
    prefix = "edit-" if editor_group_size == 1 else f"{Path(observation['editor_source']).stem}-edit-"
    for edit_index, edit in enumerate(observation["edits"]):
        if edit["saved"] != f"{prefix}{edit_index}.SLDPRT":
            raise ValueError("invalid saved edit identity")
        path = folder / edit["saved"]
        yield SavedEdit(
            index, edit_index, path, FileHash(path),
            life["pid"], observation["editor_session"], life["ended"],
        )


class TrialReopens:
    def __init__(self, samples, file_limit, on_complete):
        self.trials = [sample.get("trial_index") for sample in samples]
        self.keys = [
            (trial is None, index if trial is None else trial)
            for index, trial in enumerate(self.trials)
        ]
        self.editor_counts = Counter(self.keys)
        self.remaining_editors = self.editor_counts.copy()
        self.edits = defaultdict(list)
        self.healthy_editors = Counter()
        self.pending_reopens = {}
        self.ready = deque()
        self.ready_files = 0
        self.file_limit = file_limit
        self.on_complete = on_complete

    def editor_finished(self, index, edits=(), *, healthy=False):
        key = self.keys[index]
        self.remaining_editors[key] -= 1
        self.edits[key].extend(edits)
        if healthy and edits:
            self.healthy_editors[key] += 1
        if self.remaining_editors[key]:
            return
        saved = sorted(self.edits.pop(key), key=lambda edit: (edit.case_index, edit.edit_index))
        trial = self.trials[index]
        if self.on_complete is not None and trial is not None and self.healthy_editors[key] == self.editor_counts[key]:
            self.pending_reopens[trial] = {(edit.case_index, edit.edit_index) for edit in saved}
        if saved:
            self.ready.append((key, saved, len(saved) > self.file_limit))
            self.ready_files += len(saved)

    def order_by_trial(self):
        self.ready = deque(sorted(self.ready, key=lambda cohort: cohort[0]))

    def take_group(self):
        group = []
        while self.ready and len(group) < self.file_limit:
            key, saved, can_split = self.ready[0]
            available = self.file_limit - len(group)
            if len(saved) > available and not can_split:
                break
            self.ready.popleft()
            group.extend(saved[:available])
            if len(saved) > available:
                self.ready.appendleft((key, saved[available:], can_split))
        self.ready_files -= len(group)
        return group

    def reopen_finished(self, index, edit_index, result):
        trial = self.trials[index]
        if self.on_complete is None or trial not in self.pending_reopens:
            return
        if not (CheckMeasurement(result) and DesktopLoadClean(result)):
            del self.pending_reopens[trial]
            return
        pending = self.pending_reopens[trial]
        pending.remove((index, edit_index))
        if not pending:
            del self.pending_reopens[trial]
            self.on_complete(trial)


def verification_groups(
    stack, initial, reopen, samples, workers, reopen_size, editor_size, comparisons, schedule, on_trial_reopened, capacity=None,
):
    pool = stack.enter_context(ThreadPoolExecutor(max_workers=workers))
    pipelined = schedule == "staggered" and workers > 1
    pending = dict(enumerate(samples))
    ready_editors = deque()
    ready = TrialReopens(samples, reopen_size, on_trial_reopened)
    editing = {}
    reopening = {}
    initial_by_index = {}
    reopened = {}
    preparation_failures = {}
    editor_failures = {}
    reopen_failures = {}
    processes = OwnedDesktopProcesses()
    group_ids = count()
    phased_ordered = False
    verifier_burst = 0
    cancelled = Event()

    def run_group(action, group):
        if capacity is None:
            return action(group)
        with capacity.cancel_on(cancelled):
            return action(group)

    try:
        while pending or ready_editors or ready.ready or editing or reopening:
            waiting_sources = set()
            for idx, sample in tuple(pending.items()):
                source_ready = sample.get("source_ready")
                if source_ready is not None and not source_ready.done():
                    waiting_sources.add(source_ready)
                    continue
                del pending[idx]
                try:
                    samples[idx] = ResolveDesktopSample(sample)
                except DesktopCaseRejected as failure:
                    preparation_failures[idx] = failure
                    ready.editor_finished(idx)
                    continue
                ready_editors.append(idx)
            while len(editing) + len(reopening) < workers:
                editor_ready = bool(ready_editors) and not (
                    pending and editing and len(ready_editors) < editor_size
                )
                editors_remaining = bool(pending or ready_editors or editing)
                if not pipelined and not editors_remaining and not phased_ordered:
                    ready.order_by_trial()
                    phased_ordered = True
                verifier_ready = bool(ready.ready) and (pipelined or not editors_remaining)
                if verifier_ready and pipelined and editors_remaining and reopening and ready.ready_files < reopen_size:
                    verifier_ready = False
                if verifier_ready and (not editor_ready or verifier_burst < MAX_VERIFIER_BURST):
                    group = ready.take_group()
                    reopening[pool.submit(run_group, reopen, group)] = group, next(group_ids)
                    verifier_burst = verifier_burst + 1 if editor_ready else 0
                elif editor_ready:
                    group = [ready_editors.popleft() for _ in range(min(editor_size, len(ready_editors)))]
                    editing[pool.submit(run_group, initial, group)] = group, next(group_ids)
                    verifier_burst = 0
                else:
                    break
            done, _ = wait(
                {*editing, *reopening, *waiting_sources}, timeout=1 if comparisons is not None else None,
                return_when=FIRST_COMPLETED,
            )
            for future in sorted(done - waiting_sources, key=lambda job: job not in editing):
                if future in editing:
                    indexes, group_id = editing.pop(future)
                    try:
                        observations = future.result()
                    except DesktopGroupFailure as failure:
                        editor_failures.update(dict.fromkeys(indexes, failure))
                        for index in indexes:
                            ready.editor_finished(index)
                        continue
                    for idx, pair in zip(indexes, observations, strict=True):
                        folder, record = pair
                        new_lifetime = record["nonce"] not in processes.by_nonce
                        life = processes.register("editor", group_id, record)
                        if new_lifetime and capacity is not None:
                            capacity.note_native_lifetime(life.get("operation", "edit"), life)
                        initial_by_index[idx] = pair
                        if record.get("status") != "measured" or record.get("load_errors"):
                            ready.editor_finished(idx)
                            continue
                        edits = tuple(saved_edits(idx, folder, record, editor_size))
                        healthy = on_trial_reopened is not None and CheckMeasurement(record) and DesktopLoadClean(record)
                        ready.editor_finished(idx, edits, healthy=healthy)
                        if comparisons is not None:
                            comparisons.submit(idx, folder, record, original=True)
                else:
                    group, group_id = reopening.pop(future)
                    try:
                        observations = future.result()
                    except DesktopGroupFailure as failure:
                        reopen_failures.update({(edit.case_index, edit.edit_index): failure for edit in group})
                        continue
                    for idx, edit_index, folder, record in observations:
                        new_lifetime = record["nonce"] not in processes.by_nonce
                        life = processes.register("reopen", group_id, record)
                        if new_lifetime and capacity is not None:
                            capacity.note_native_lifetime("reopen", life)
                        reopened[idx, edit_index] = folder, record
                        ready.reopen_finished(idx, edit_index, record)
                        if comparisons is not None and record.get("status") == "measured" and not record.get("load_errors"):
                            comparisons.submit(idx, folder, record, original=False)
            if comparisons is not None:
                comparisons.advance()
    finally:
        if capacity is not None and (editing or reopening):
            capacity.cancel_admissions(cancelled)
        for future in (*editing, *reopening):
            future.cancel()
    return initial_by_index, reopened, preparation_failures, editor_failures, reopen_failures


def reject_group(failure, stage):
    raise DesktopCaseRejected(
        str(failure), stage=stage,
        details={"kind": failure.kind, "session_directory": failure.folder.name, "native_failure": failure.failure},
    ) from failure


def prepare_reopens(
    session, samples, workers, reopen_group_size, editor_group_size=1, comparison_workers=1, *,
    comparison_capacity=None, schedule="phased", on_trial_reopened=None, on_native_complete=None,
):
    if schedule not in ("staggered", "phased"):
        raise ValueError("native verification schedule must be staggered or phased")
    if reopen_group_size < 1 or editor_group_size < 1:
        raise ValueError("native verification group sizes must be positive")
    if callable(comparison_workers) and comparison_capacity is None:
        comparison_capacity = comparison_workers
        comparison_workers = 32
    if not 1 <= comparison_workers <= 32:
        raise ValueError("offline comparison width must be between 1 and 32")
    samples = list(samples)

    def initial(group):
        inputs = []
        requests = []
        for index in group:
            sample = samples[index]
            if editor_group_size > 1 and sample.get("source_path") is not None:
                inputs.append(sample["source_path"])
            else:
                data = sample["load"]()
                if hashlib.sha256(data).hexdigest() != sample["sha256"]:
                    raise ValueError("candidate bytes differ from the batch input")
                inputs.append(data)
            requests.append(
                {
                    "source": f"Part{index:04}Source.SLDPRT",
                    "role": "candidate",
                    "configuration": sample.get("configuration"),
                    "source_sha256": sample["sha256"],
                }
            )
        if editor_group_size == 1:
            if getattr(session, "attempt_ledger", None) is not None:
                folder, result = session.run(
                    {**requests[0], "operation": "measure", "source": "source.SLDPRT", "cohort_case_index": group[0]},
                    payload=inputs[0],
                )
            else:
                folder, result = next(
                    session.measure(
                        "solidworks", None, inputs[0], ".SLDPRT", "candidate", requests[0]["configuration"]
                    )
                )
            request = requests[0]
            if (
                result["source_sha256"] != request["source_sha256"]
                or result.get("requested_configuration", request["configuration"]) != request["configuration"]
            ):
                raise ValueError("native editor returned a different case identity")
            return [(folder, {**result, "editor_source": "source.SLDPRT", "editor_session": result["nonce"]})]
        return [
            (folder, {**result, "editor_session": result["nonce"], "editor_source": result["group_source"]})
            for folder, result in group_observations(session, "edit", requests, inputs)
        ]

    def reopen(group):
        requests = [
            {
                "source": f"Part{edit.case_index:04}Edit{edit.edit_index:02}.SLDPRT",
                "role": "control",
                "configuration": samples[edit.case_index].get("configuration"),
                "source_sha256": edit.digest,
            }
            for edit in group
        ]
        observations = group_observations(session, "reopen", requests, [edit.path for edit in group])
        reopened = []
        for edit, (folder, result) in zip(group, observations, strict=True):
            life = confirmed_lifetime(result)
            if life["started"] < edit.editor_ended or life["pid"] == edit.editor_pid or result["nonce"] == edit.editor_session:
                raise ValueError("saved edit lacks independent fresh-process measurement")
            reopened.append((
                edit.case_index, edit.edit_index, folder,
                {
                    **result,
                    "reopen_session": result["nonce"],
                    "reopen_source": result["group_source"],
                    "editor_exit_proof": {
                        "pid": edit.editor_pid, "session": edit.editor_session, "ended": edit.editor_ended,
                    },
                },
            ))
        return reopened

    with ExitStack() as stack:
        comparisons = (
            stack.enter_context(ComparisonQueue(samples, comparison_workers, comparison_capacity))
            if comparison_workers > 1 and samples
            else None
        )
        initial_by_index, reopened, preparation_failures, editor_failures, reopen_failures = verification_groups(
            stack, initial, reopen, samples,
            workers, reopen_group_size, editor_group_size, comparisons, schedule, on_trial_reopened,
            getattr(session, "capacity", None),
        )
        if (
            on_native_complete is not None
            and samples
            and not (preparation_failures or editor_failures or reopen_failures)
            and len(initial_by_index) == len(samples)
            and all(record.get("edits") for _, record in initial_by_index.values())
            and all(record.get("status") == "measured" and not record.get("load_errors") for _, record in reopened.values())
            and set(reopened) == {
                (index, edit_index)
                for index, (_, record) in initial_by_index.items()
                for edit_index in range(len(record["edits"]))
            }
        ):
            for index, (_, observed) in initial_by_index.items():
                sample = samples[index]
                DesktopIdentity(observed, sample["sha256"], sample.get("configuration"), ("measure", "edit"))
            for (index, _), (_, observed) in reopened.items():
                DesktopIdentity(observed, observed["source_sha256"], samples[index].get("configuration"), ("reopen",))
            on_native_complete()
        comparison_results = comparisons.finish() if comparisons is not None else None

    def for_case(idx):
        edit_index = 0

        def measured(application, availability, payload, suffix, role, configuration=None):
            nonlocal edit_index
            if role == "candidate":
                if idx in preparation_failures:
                    raise preparation_failures[idx]
                if idx in editor_failures:
                    reject_group(editor_failures[idx], "editor")
                pair = initial_by_index[idx]
            else:
                edit_key = idx, edit_index
                edit_index += 1
                if edit_key in reopen_failures:
                    reject_group(reopen_failures[edit_key], "reopen")
                pair = reopened[edit_key]
            if pair[1]["source_sha256"] != hashlib.sha256(payload).hexdigest() or configuration != samples[
                idx
            ].get("configuration"):
                raise ValueError("native result does not bind this case")
            yield pair

        if comparison_results is not None and samples[idx].get("neutral_path") is None:

            def offline_comparison(payload, result, configuration):
                if configuration != samples[idx].get("configuration"):
                    raise ValueError("offline comparison configuration differs from the native request")
                key = observation_key(hashlib.sha256(payload).hexdigest(), result, configuration)
                if key not in comparison_results[idx]:
                    raise ValueError("offline comparison does not bind this payload and native observation")
                outcome = comparison_results[idx][key]
                if isinstance(outcome, ComparisonInputRejected):
                    stage = "reopen_comparison" if "reopen_session" in result else "editor_comparison"
                    raise DesktopCaseRejected(outcome.reason, stage=stage)
                return outcome

            measured.offline_comparison = offline_comparison
        return measured

    return for_case
