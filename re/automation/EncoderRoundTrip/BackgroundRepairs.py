import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event, Lock

from Sessions import write_private
from Supervisor import Busy


class BackgroundRepairs:
    def __init__(self, root, directory, plan, plan_hash, context=None, *, tooling_root=None, controller_revision=None):
        from EncoderRoundTrip.CatalogueProgramme import repair_directory

        self.root = root
        self.directory = directory
        self.plan = plan
        self.plan_hash = plan_hash
        self.tooling = bool((context or {}).get("tooling"))
        self.tooling_root = tooling_root or root
        from EncoderRoundTrip.CatalogueProgramme import revision
        self.controller_revision = controller_revision or revision(self.tooling_root)
        self.seed = (context or {}).get("source") or plan.get("saved_catalogue")
        self.output = Path(context["state"]) if context and context.get("state") else repair_directory(directory, plan)
        self.queue = directory / "RepairQueue"
        self.queue.mkdir(mode=0o700, exist_ok=True)
        self.stopping = Event()
        self.blocked = Event()
        self.waiting = Event()
        self.worker = ThreadPoolExecutor(max_workers=2, thread_name_prefix="capture-repair")
        self.futures = {}
        self.guard = Lock()
        self.closing = Event()

    def eligibility(self):
        from CatalogueReplay import sha256
        paths = [*self.output.glob("*/EvidenceRequests.json"), *self.output.glob("*/Intakes/*/EvidenceRequests.json")]
        intakes = sorted({sha256(path.read_bytes()) for path in paths})
        return {"profile": self.plan["codex_repair"], "source_revision": self.plan["source_revision"],
                "controller_revision": self.controller_revision, "intakes": intakes}

    def submit(self, record, *, seed=False):
        from CatalogueReplay import pinned_file
        from EncoderRoundTrip.CatalogueProgramme import sha256

        if not self.plan.get("codex_repair") or not record.get("catalogue_result_sha256"):
            return
        source = (Path(self.seed["path"]) if seed
                  else self.directory / record["catalogue_result"])
        if not seed and (record.get("plan_sha256") != self.plan_hash or
                         type(record.get("chunk")) is not int or
                         record["catalogue_result"] != f"CatalogueChunk{record['chunk']:06}.json"):
            raise ValueError("background repair requires a sealed catalogue chunk")
        pinned_file(source, record["catalogue_result_sha256"])
        store = source.parent / "Store" if seed else self.directory / "Catalogue/Store"
        entry = {
            "schema": 1, "plan_sha256": self.plan_hash,
            "source": str(source), "store": str(store),
            "catalogue_sha256": record["catalogue_result_sha256"], "seed": seed,
            "repair_state": str(self.output),
            "eligibility": self.eligibility(),
        }
        if self.tooling:
            entry["tooling"] = True
            if record.get("reader_report"):
                entry["reader"] = {"path": str(self.directory / record["reader_report"]),
                                   "sha256": record["reader_report_sha256"]}
        self.schedule(entry)

    def schedule(self, entry):
        from CatalogueReplay import sha256
        key = sha256(json.dumps(entry, sort_keys=True).encode())
        path = self.queue / (key + ".json")
        future = None
        with self.guard:
            if path.exists():
                if json.loads(path.read_bytes()) != entry:
                    raise ValueError("repair queue binding changed")
            else:
                write_private(path, entry)
            order = self.queue / (key + ".Schedule.json")
            if not order.is_file():
                sequence = 1 + max((json.loads(row.read_bytes())["sequence"] for row in self.queue.glob("*.Schedule.json")), default=0)
                write_private(order, {"sequence": sequence})
            if key not in self.futures and not self.closing.is_set() and not self.stopping.is_set():
                future = self.worker.submit(self.repair, key, entry)
                self.futures[key] = future
        if future is not None:
            future.add_done_callback(self.publish)

    def publish(self, future):
        self.reconsider()
        self.status()

    def reconsider(self):
        if self.closing.is_set() or self.stopping.is_set() or not self.plan.get("codex_repair"):
            return
        eligible = self.eligibility()
        for path in tuple(self.queue.glob("*.Result.json")):
            result = json.loads(path.read_bytes())
            entry = result.get("entry")
            if (result.get("status") == "blocked" and result.get("supplemental_blocker") and entry
                    and entry.get("eligibility") != eligible):
                self.schedule({**entry, "eligibility": eligible})

    def interrupted(self):
        from EncoderRoundTrip.CatalogueProgramme import requested_action

        return self.stopping.is_set() or bool(requested_action(self.directory))

    def repair(self, key, entry):
        path = self.queue / (key + ".Result.json")
        if path.exists():
            previous = json.loads(path.read_bytes())
            if previous.get("entry") != entry:
                raise ValueError("repair queue result does not bind its snapshot")
            if previous.get("offline_finished") or previous.get("status") == "blocked":
                return previous
        if self.interrupted():
            return {"status": "paused", "offline_finished": False}
        try:
            while True:
                try:
                    if self.interrupted():
                        raise InterruptedError("repair paused before retrying shared ownership")
                    self.check_revisions()
                    result = self.run_entry(entry)
                    break
                except Busy:
                    self.waiting.set()
                    write_private(path, {"status": "waiting_for_shared_repair", "offline_finished": False, "entry": entry})
                    self.status()
                    if self.stopping.wait(0.5) or self.interrupted():
                        raise InterruptedError("repair paused while waiting for shared state")
                finally:
                    self.waiting.clear()
            result = {**result, "status": "finished" if result["offline_finished"] else "blocked"}
        except InterruptedError:
            result = {"status": "paused", "offline_finished": False}
        except Exception as error:
            result = {"status": "blocked", "offline_finished": False,
                      "error": f"{type(error).__name__}: {error}"[:2048]}
        result = {**result, "entry": entry}
        write_private(path, result)
        return result

    def run_entry(self, entry):
        from GapRepair.Run import process

        tooling = None
        if entry.get("tooling"):
            from EncoderRoundTrip.ToolingRepair import repair_tooling
            tooling = repair_tooling(
                self.tooling_root, Path(entry["source"]), entry["catalogue_sha256"],
                Path(entry["store"]), self.plan["codex_repair"], self.output,
                self.plan["source_revision"], self.interrupted,
                reader=entry.get("reader"),
                guard=self.check_revisions,
            )
        if tooling is not None:
            result = {"offline_finished": tooling["status"] == "recovered_offline",
                      "tooling_repair": tooling, "native_acceptance": "not_established"}
        else:
            result = process(
                self.root, Path(entry["source"]), entry["catalogue_sha256"],
                self.plan["codex_repair"], self.output,
                self.plan["source_revision"], self.interrupted, store=Path(entry["store"]),
                guard=self.check_revisions,
            )
        return result

    def check_revisions(self):
        from EncoderRoundTrip.CatalogueProgramme import revision
        if (revision(self.root) != self.plan["source_revision"] or
                revision(self.tooling_root) != self.controller_revision):
            raise ValueError("capture or controller checkout changed while repairs were pending")

    def status(self):
        with self.guard:
            futures = tuple(self.futures.values())
            latest = {}
            for entry_path in self.queue.glob("*.json"):
                entry = json.loads(entry_path.read_bytes())
                if "eligibility" not in entry or "catalogue_sha256" not in entry:
                    continue
                stable = json.dumps({key: value for key, value in entry.items() if key != "eligibility"}, sort_keys=True)
                key = entry_path.stem
                order = self.queue / (key + ".Schedule.json")
                sequence = json.loads(order.read_bytes())["sequence"] if order.is_file() else 0
                if stable not in latest or sequence > latest[stable][0]:
                    result_path = self.queue / (key + ".Result.json")
                    result = json.loads(result_path.read_bytes()) if result_path.is_file() else None
                    latest[stable] = (sequence, key, result)
            active_blocked = [key for _, key, result in latest.values() if result and result.get("status") == "blocked"]
            self.blocked.clear()
            if active_blocked:
                self.blocked.set()
        complete = sum(future.done() for future in futures)
        status = {
            "schema": 1, "plan_sha256": self.plan_hash,
            "queued_snapshots": len(futures), "finished_snapshots": complete,
            "pending_snapshots": len(futures) - complete,
            "running_snapshots": sum(future.running() for future in futures),
            "resolver_snapshot_ceiling": 2,
            "repair_blocked": bool(active_blocked),
            "active_blocked_entries": active_blocked,
            "waiting_for_shared_repair": self.waiting.is_set(),
            "native_dispatch_waits_for_repairs": False,
            "blocked_entries_quarantined": True,
        }
        write_private(self.queue / "Status.json", status)
        return status

    def close(self, *, interrupt=False):
        if interrupt:
            self.stopping.set()
        while True:
            with self.guard:
                futures = tuple(self.futures.values())
            for future in futures:
                future.result()
            self.reconsider()
            with self.guard:
                if all(future.done() for future in self.futures.values()):
                    self.closing.set()
                    break
        self.worker.shutdown(wait=True)
        for future in self.futures.values():
            future.result()
        return self.status()
