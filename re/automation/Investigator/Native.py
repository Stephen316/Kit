import json
import subprocess
import sys
import math
import os
from pathlib import Path
from time import sleep
from datetime import datetime, timezone

from InferenceGrid.Authoring.BuildAuthorPlan import BuildAuthorPlan
from InferenceGrid.FeatureSpecs import ReadSpecs
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import KDefaultParams
from Investigator.Storage import digest, record, read, now
from Processes import process_start


class Native:
    def __init__(self, root, directory, host, evidence, stop, shared=None, host_sha256=None):
        self.root, self.directory, self.host = root, directory, host
        self.evidence, self.stop = evidence, stop
        self.catalogue_path = root / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json"
        catalogue = read(self.catalogue_path)
        self.features = {feature["id"] for family in catalogue["families"] for feature in family["subfeatures"]}
        self.processes = {}
        self.shared = shared or directory
        self.host_sha256 = host_sha256
        self.loaded = set()
        for path in (directory / "Native").glob("*/State.json"):
            state = read(path)
            if state["status"] in {"finished", "evidence_imported"}:
                self.evidence.add_capture(Path(state["output"]))
                self.loaded.add(state["handle"])

    def recipes(self, feature=None):
        rows = []
        written_specs = ReadSpecs(ValidateRoutes=False)
        for key in sorted(self.features):
            if feature is not None and key != feature:
                continue
            written = written_specs["recipes"].get(written_specs["index"].get(key))
            if written is None:
                continue
            descriptor = KRecipeBuilders.get(written["id"])
            pair = written.get("pair_recipe")
            modes = (descriptor["modes"] if descriptor is not None else
                     ("qualification",) if pair == "P02" else ("discovery",) if pair in {"P01", "P03", "P04"} else ())
            modes = [mode for mode in modes if mode in {"discovery", "qualification"}]
            if modes:
                rows.append({"feature": key, "modes": modes,
                             "parameters": descriptor["defaults"] if descriptor else
                             KDefaultParams[pair],
                             "domains": descriptor["domains"] if descriptor else
                             {parameter: (0.0001, 100000) for parameter in KDefaultParams[pair]},
                             "domain_basis": "registered_builder" if descriptor else "positive_paired_parameters_with_bounded_capture_guard"})
        return {"recipes": rows, "holdout_campaign": "not authorized for agent dispatch"}

    def owned(self):
        rows = []
        for path in sorted((self.directory / "Native").glob("*/State.json")):
            state = read(path)
            rows.append({"capture_id": state["handle"], "status": state["status"],
                         **{key: state.get(key) for key in ("feature", "quantity", "values", "mode")}})
        return rows

    def start(self, feature, quantity, values, mode="qualification", hypothesis=""):
        unavailable = self.host_status()
        if unavailable is not None:
            return unavailable
        if mode not in {"discovery", "qualification"} or not isinstance(values, list) or not 3 <= len(values) <= 7:
            raise ValueError("targeted capture needs three to seven controls in an approved mode")
        if len(set(values)) != len(values) or any(type(value) not in (int, float) for value in values):
            raise ValueError("targeted capture controls must be distinct finite numbers")
        recipe = next((row for row in self.recipes(feature)["recipes"] if mode in row["modes"]), None)
        if (recipe is None or quantity not in recipe["domains"] or
                any(not math.isfinite(value) or not recipe["domains"][quantity][0] <= value <= recipe["domains"][quantity][1] for value in values)):
            raise ValueError("capture quantity or values are outside registered domains and modes")
        rows = [{"application": "solidworks", "feature": feature, "parameters": {quantity: value}}
                for value in values]
        for prior in (self.directory / "Native").glob("*/State.json"):
            state = read(prior)
            if (state.get("feature"), state.get("quantity"), state.get("values"), state.get("mode")) == (feature, quantity, values, mode):
                return self.status(state["handle"])
        key = digest([feature, quantity, values, mode])
        folder = self.directory / "Native" / key[:16]
        handle = "capture-" + key[:16]
        state_path = folder / "State.json"
        if state_path.exists():
            state = read(state_path)
            if digest([state["feature"], state["quantity"], state["values"], state["mode"]]) != key:
                raise ValueError("capture identity prefix collision")
            return self.status(handle)
        for prior in (self.directory / "Native").glob("*/State.json"):
            state = read(prior)
            if state["status"] in {"launching", "running", "interrupted"}:
                raise ValueError("resolve or drain the previously owned native capture first")
        folder.mkdir(parents=True, mode=0o700)
        cases = folder / "Cases.json"
        record(cases, {"schema_version": 1, "cases": rows})
        from InferenceGrid.FeatureCatalogue import ReadCatalogue
        catalogue = ReadCatalogue(self.catalogue_path, None)
        plan = BuildAuthorPlan({"solidworks": catalogue}, "preflight", cases, mode, "baseline")
        if len(plan["samples"]) != len(values) or any(row["case"]["recipe"] == "P05" for row in plan["samples"].values()):
            raise ValueError("targeted capture changed scope or selected reserved holdouts")
        output = folder / "Capture"
        command = [sys.executable, "-B", str(self.root / "re/automation/InferenceGrid/RunFeatureCatalogue.py"),
                   "--directory", str(output), "--solidworks-catalogue", str(self.catalogue_path),
                   "--author-samples", "--authoring-cases", str(cases), "--capture-mode", mode,
                   "--authoring-grid", "baseline", "--native-ready", "--solidworks-host", str(self.host),
                   "--reserved-memory-mib", "2048", "--max-seconds", "3600"]
        record(state_path, {"handle": handle, "status": "launching", "pid": None,
                            "feature": feature, "quantity": quantity, "values": values,
                            "mode": mode, "hypothesis": hypothesis, "output": str(output),
                            "command": command, "root": str(self.root), "shared": str(self.shared), "launch_at": now()})
        log = (folder / "Native.log").open("xb")
        try:
            worker = Path(__file__).with_name("NativeWorker.py")
            process = subprocess.Popen([sys.executable, "-B", str(worker), str(state_path)],
                                       cwd=self.root, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        finally:
            log.close()
        self.processes[handle] = process
        return {"status": "running", "capture_id": handle, "requested_cases": len(values),
                "controls": "fresh-process checks remain enforced"}

    def locate(self, capture_id):
        for path in (self.directory / "Native").glob("*/State.json"):
            state = read(path)
            if state["handle"] == capture_id:
                return path, state
        raise ValueError("capture id is not owned by this investigation")

    def host_status(self):
        if self.host is None:
            return {"status": "capability_unavailable", "capability": "native_host"}
        if self.host_sha256 is not None and digest(self.host.read_bytes()) != self.host_sha256:
            return {"status": "capability_unavailable", "capability": "native_host_identity_changed"}
        if read(self.host).get("verification_mode") != "fresh_process":
            return {"status": "capability_unavailable", "capability": "independent_native_host",
                    "reason": "native evidence requires the pinned trusted fresh process host profile"}
        return None

    def status(self, capture_id):
        path, state = self.locate(capture_id)
        output = Path(state["output"])
        result = output / "CatalogueResult.json"
        if state["status"] in {"exited", "finished", "failed", "evidence_imported", "native_capture_incomplete"} and result.is_file():
            summary = self.evidence.add_capture(output) if capture_id not in self.loaded else state.get("result")
            if summary is None:
                summary = self.evidence.add_capture(output)
            self.loaded.add(capture_id)
            state["result"] = summary
            state["status"] = "evidence_imported" if summary["native_verified_cases"] else "native_capture_incomplete"
            record(path, state)
            return {"capture_id": capture_id, "child_exit_code": state.get("exit_code"),
                    "worker_error": state.get("error_class"), **summary}
        if state["status"] == "exited":
            state.update(status="failed")
            record(path, state)
        if state["status"] == "running" and process_start(state["pid"], live=True) != state["process_start"]:
            state.update(status="interrupted")
            record(path, state)
        if state["status"] == "launching" and (datetime.now(timezone.utc) - datetime.fromisoformat(state["launch_at"])).total_seconds() > 60:
            state.update(status="interrupted")
            record(path, state)
        return {"status": state["status"], "capture_id": capture_id}

    def resume(self, capture_id):
        current = self.status(capture_id)
        if (current["status"] not in {"failed", "interrupted", "native_capture_incomplete"}
                and not (current["status"] == "native_evidence_available" and current.get("native_stage") == "partial")):
            raise ValueError("only an exited or interrupted owned capture can resume")
        unavailable = self.host_status()
        if unavailable is not None:
            return unavailable
        path, state = self.locate(capture_id)
        if not (Path(state["output"]) / "AuthoringRun.json").is_file():
            raise ValueError("native capture has no durable prepared run to resume")
        record(path.with_name("Previous-" + digest(state) + ".json"), state)
        self.loaded.discard(capture_id)
        state.update(status="launching", pid=None, exit_code=None, result=None, launch_at=now(), command=[sys.executable, "-B",
            str(self.root / "re/automation/InferenceGrid/RunFeatureCatalogue.py"), "--directory", state["output"],
            "--resume", "--native-ready", "--max-seconds", "3600"])
        record(path, state)
        with path.with_name("Native.log").open("ab") as log:
            subprocess.Popen([sys.executable, "-B", str(Path(__file__).with_name("NativeWorker.py")), str(path)],
                             cwd=self.root, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        return {"status": "running", "capture_id": capture_id, "resumed": True}

    def wait(self, capture_id):
        while True:
            result = self.status(capture_id)
            if result["status"] not in {"running", "launching"}:
                return result
            if self.stop():
                _, state = self.locate(capture_id)
                command = [sys.executable, str(self.root / "re/automation/InferenceGrid/RunFeatureCatalogue.py"),
                           "--directory", state["output"], "--pause"]
                subprocess.run(command, cwd=self.root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=30, check=False)
                raise InterruptedError("native capture is draining after pause")
            sleep(1)
