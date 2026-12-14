import os
import signal
import subprocess
from pathlib import Path

from Investigator.Actions import validate
from Investigator.Broker import Broker
from Investigator.Evidence import Evidence
from Investigator.Native import Native
from Investigator.Privacy import check_public, clean_error
from Investigator.Source import Sources
from Investigator.Storage import authorize, digest, git, now, read, record, reserve
from Investigator.Transport import decide
from Investigator.Verify import Verification
from Investigator.Loader import Loader
from Investigator.Runtime import inspect_runtime
from Investigator.Progress import Progress, lineage, bounded_row
from Investigator.RepairIntake import load_requests, import_charges
from Investigator.RepairLoop import RepairLoop
from Processes import process_start
from Supervisor import lock


def frozen(root, revision):
    if git(root, "rev-parse", "HEAD") != revision:
        raise ValueError("trusted source root differs from its configured immutable revision")
    if git(root, "status", "--porcelain", "--untracked-files=no", "--", "src", "Cli", "re/automation", "tools"):
        raise ValueError("trusted executor source has local modifications")


def configuration(path, root):
    spec = read(path, 1024 * 1024)
    required = {"schema", "directory", "shared_ledger", "controller_revision", "native_root", "native_revision",
                "host", "catalogues", "authorization", "image", "model", "effort", "objective", "no_progress_limit"}
    if set(spec) - {"host_sha256", "loader", "repairs"} != required or spec["schema"] != 1 or type(spec["no_progress_limit"]) is not int or not 2 <= spec["no_progress_limit"] <= 12:
        raise ValueError("investigator configuration fields are invalid")
    if len(spec["controller_revision"]) != 40 or len(spec["native_revision"]) != 40:
        raise ValueError("full immutable source revisions are required")
    if (spec["model"], spec["effort"]) not in {("gpt-6.2-sol", "medium"), ("gpt-6.1-terra", "low")}:
        raise ValueError("unsupported authorized model routing")
    check_public(spec["objective"])
    if spec["host"] is not None and digest(Path(spec["host"]).read_bytes()) != spec.get("host_sha256"):
        raise ValueError("native host requires its exact private configuration byte pin")
    frozen(root, spec["controller_revision"])
    frozen(Path(spec["native_root"]), spec["native_revision"])
    return spec


def run(path, root, *, steps=None, upgrade_from=None, admit_loader=None, admit_retained=None, admit_objective=None, admit_repairs=None):
    spec = configuration(path, root)
    intake = load_requests(spec.get("repairs"))
    runtime = inspect_runtime(spec)
    directory = Path(spec["directory"]).resolve()
    loader = Loader(spec.get("loader"), directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    owner = lock(directory / "Investigator.lock")
    stopped = False
    previous_handlers = {}

    def interrupt(number, frame):
        nonlocal stopped
        stopped = True

    def stop():
        pause = directory / "Pause.json"
        resume = directory / "Resume.json"
        return stopped or (pause.exists() and (not resume.exists() or read(resume)["pause_sha256"] != digest(read(pause))))

    for number in (signal.SIGINT, signal.SIGTERM):
        previous_handlers[number] = signal.signal(number, interrupt)
    if os.name == "nt":
        previous_handlers[signal.SIGBREAK] = signal.signal(signal.SIGBREAK, interrupt)
    state = {"status": "starting", "pid": os.getpid(), "process_start": process_start(os.getpid()),
             "started_at": now(), "revision": spec["controller_revision"], "native_revision": spec["native_revision"]}
    state_path = directory / "Status.json"
    admitted = False
    try:
        identity = digest(spec)
        manifest_path = directory / "Manifest.json"
        prior = read(manifest_path) if manifest_path.exists() else None
        source_relative = prior.get("sources_relative", ".") if prior else "."
        configurations = lineage(directory, prior)
        historical_scopes = list(configurations)
        if prior and prior["configuration_sha256"] != identity:
            previous = prior["configuration"]
            if upgrade_from != previous["controller_revision"] or len(upgrade_from) != 40:
                raise ValueError("saved investigation configuration is immutable without its exact controller upgrade authority")
            expected = {**previous, "controller_revision": spec["controller_revision"]}
            if admit_repairs is not None:
                if (previous.get("repairs") is not None or intake is None
                        or admit_repairs != digest(spec["repairs"])):
                    raise ValueError("repair admission requires the exact additive operator binding")
                expected["repairs"] = spec["repairs"]
            if admit_objective is not None:
                if spec["objective"] == previous["objective"] or admit_objective != digest({
                        "previous_configuration_sha256": prior["configuration_sha256"],
                        "controller_revision": spec["controller_revision"], "objective": spec["objective"]}):
                    raise ValueError("objective admission requires the exact operator binding and checked revision")
                expected["objective"] = spec["objective"]
            if admit_retained is not None:
                prior_loader = previous.get('loader')
                next_loader = spec.get('loader')
                if (not isinstance(prior_loader, dict) or 'retained' in prior_loader or not isinstance(next_loader, dict)
                        or {k: v for k, v in next_loader.items() if k != 'retained'} != prior_loader
                        or 'retained' not in next_loader or digest(next_loader['retained']) != admit_retained):
                    raise ValueError('retained admission requires the exact additive operator binding')
                expected['loader'] = next_loader
            if admit_loader is not None:
                if previous.get("loader") is not None or spec.get("loader") is None or admit_loader != digest(spec["loader"]):
                    raise ValueError("loader admission requires the exact new operator binding digest")
                expected["loader"] = spec["loader"]
            if expected != spec:
                raise ValueError("controller upgrades cannot change native host evidence ledger or authorization inputs")
            git(root, "merge-base", "--is-ancestor", upgrade_from, spec["controller_revision"])
            if git(root, "diff", "--name-only", upgrade_from, spec["controller_revision"], "--", "src/convert/adapters/solidworks"):
                raise ValueError("controller upgrade requires unchanged pinned decoder source")
            source_relative = "SourceGenerations/" + identity
            state["upgraded_from"] = upgrade_from
        elif upgrade_from is not None or admit_loader is not None or admit_retained is not None or admit_objective is not None or admit_repairs is not None:
            raise ValueError("upgrade authority requires a changed saved controller revision")
        historical_scopes = [scope for scope in historical_scopes if scope != identity]
        progress = Progress(Path(spec["shared_ledger"]), historical_scopes, configurations, spec, root)
        historical = progress.page(0)["rows"]
        progress_index = progress.index()
        if prior and prior["configuration_sha256"] != identity:
            record(directory / "Upgrades" / (prior["configuration_sha256"] + ".Manifest.json"), prior)
            if state_path.exists():
                record(directory / "Upgrades" / (prior["configuration_sha256"] + ".Status.json"), read(state_path))
        admitted = True
        record(manifest_path, {"configuration_sha256": identity, "configuration": spec, "sources_relative": source_relative,
                              "prior_scopes": historical_scopes})
        record(directory / "Progress.json", progress_index)
        import_charges(Path(spec["shared_ledger"]), intake, spec["authorization"], stop)
        sources = Sources(root, directory / source_relative, spec["controller_revision"])
        catalogues = list(spec["catalogues"])
        if intake and intake["catalogue"] not in catalogues:
            catalogues.append(intake["catalogue"])
        from Investigator.HostHistory import admitted_rosters, historical_intake_catalogue

        historical_investigators = {}
        for scope, prior_configuration in configurations.items():
            bindings = [*prior_configuration["catalogues"], *historical_intake_catalogue(prior_configuration.get("repairs"))]
            historical_investigators[scope] = admitted_rosters(bindings)
        evidence = Evidence(catalogues, directory, holdout_store=Path(spec["shared_ledger"]), intake=intake,
                            historical_investigators=historical_investigators, historical_configurations=configurations)
        native = Native(Path(spec["native_root"]), directory, Path(spec["host"]) if spec["host"] else None,
                        evidence, stop, Path(spec["shared_ledger"]), spec.get("host_sha256"))
        verification = Verification(root, spec["controller_revision"], directory, sources, evidence, spec["image"], stop)
        repairs = RepairLoop(intake, spec, sources, evidence, stop)
        broker = Broker(sources, evidence, native, verification, loader, progress, repairs)
        decisions = Path(spec["shared_ledger"]) / "Investigator" / identity
        decisions.mkdir(parents=True, mode=0o700, exist_ok=True)
        history = []
        repeated = progress.repeats(len(evidence.catalogues))
        stalled = progress.failure_streak()
        consumed = 0
        state.update(status="running", decision_store=str(decisions), runtime=runtime)
        record(state_path, state)
        while not stop():
            if stalled >= spec["no_progress_limit"]:
                state.update(status="no_progress", retained_failure_streak=stalled)
                break
            loader.check()
            folder = decisions / f"Decision{consumed + 1:06}"
            response_path, result_path = folder / "Response.json", folder / "ToolResult.json"
            if (folder / "Request.json").exists() and not response_path.exists():
                state.update(status="interrupted_model_request", decision=consumed + 1)
                break
            if not response_path.exists():
                if steps is not None and consumed >= steps:
                    state.update(status="step_boundary")
                    break
                frozen(root, spec["controller_revision"])
                frozen(Path(spec["native_root"]), spec["native_revision"])
                reserve(Path(spec["shared_ledger"]), folder, spec["authorization"], stop)
                state.update(status="model_running", decision=consumed + 1, updated_at=now())
                record(state_path, state)
                context = {"objective": spec["objective"], "overview": evidence.overview(), "recent_history": [bounded_row(row) for row in history[-12:]],
                           "prior_history": historical,
                           "progress": progress.index(),
                           "pending_repairs": repairs.pending(),
                           "owned_native_captures": native.owned(),
                           "capabilities": {"loader_analysis": loader.capability(), "native_capture": spec["host"] is not None,
                                            "decoder_verification": "network_isolated_container", "runtime": runtime},
                           "prior_repeated_results": [{"fingerprint": key, "count": count} for key, count in repeated.items() if count > 1]}
                try:
                    response = decide(folder, evidence.provider_context(context,
                        share_failure_evidence=bool(intake and intake["profile"].get("share_failure_evidence", False))),
                        spec["model"], spec["effort"], host_disclosure_tracked=True)
                except BaseException as error:
                    record(folder / "ProviderFailure.json", {"error_class": type(error).__name__, "finished_at": now()})
                    state.update(status="provider_failed", decision=consumed + 1)
                    break
            else:
                response = validate(read(response_path))
                check_public(response)
            if result_path.exists():
                result = check_public(read(result_path))
            else:
                repeatable = {"overview", "read_source", "search_source", "failure_groups", "stream_inventory", "correlate",
                              "native_recipes", "capture_status", "wait_capture", "loader_capability", "verify",
                              "repair_requests", "retry_repair", "replay_rejection"}
                if (folder / "ToolIntent.json").exists() and response["action"]["tool"] not in repeatable:
                    state.update(status="interrupted_tool_action", decision=consumed + 1)
                    break
                action_key = digest([response["action"], sources.edits, len(evidence.catalogues)])
                if repeated.get(action_key, 0) >= spec["no_progress_limit"]:
                    state.update(status="no_progress", decision=consumed + 1, action_fingerprint=action_key)
                    break
                frozen(root, spec["controller_revision"])
                frozen(Path(spec["native_root"]), spec["native_revision"])
                loader.check()
                record(folder / "ToolIntent.json", {"action_sha256": digest(response["action"]), "started_at": now()})
                state.update(status="tool_running", tool=response["action"]["tool"], updated_at=now())
                record(state_path, state)
                try:
                    result = broker.execute(response)
                except InterruptedError:
                    state.update(status="paused_during_tool")
                    break
                except (OSError, ValueError, KeyError, TypeError, SyntaxError, ImportError, subprocess.SubprocessError) as error:
                    record(folder / "LocalToolError.json", {"error_class": type(error).__name__, "message": str(error)[:4096]})
                    result = clean_error(error, response["action"]["tool"])
                record(result_path, check_public(result))
            action_key = digest([response["action"], sources.edits, len(evidence.catalogues)])
            repeated[action_key] = repeated.get(action_key, 0) + 1
            history.append({"decision": consumed + 1, "reason": response["reason"], "action": response["action"], "result": result})
            progress.rows.append(check_public({"scope": identity, "decision": folder.name,
                "reason": response["reason"], "action": response["action"], "result": result,
                "applicability": progress.applicability(spec, response["action"], result, native.owned())}))
            record(directory / "Progress.json", progress.index())
            consumed += 1
            stalled = stalled + 1 if result.get("status") in {"tool_error", "capability_unavailable"} else 0
            state.update(status="running", completed_decisions=consumed, last_tool=response["action"]["tool"],
                         last_result_sha256=digest(result), last_action_at=now())
            record(state_path, state)
            if response["action"]["tool"] in {"stop", "publish"}:
                state.update(status="stopped" if response["action"]["tool"] == "stop" else "repair_publication_attempted")
                break
            if repeated[action_key] >= spec["no_progress_limit"] or stalled >= spec["no_progress_limit"]:
                state.update(status="no_progress", action_fingerprint=action_key)
                break
        else:
            state.update(status="paused")
        return state
    except BaseException as error:
        state.update(status="failed", error_class=type(error).__name__)
        if admitted:
            record(directory / "LocalFailure.json", {"error_class": type(error).__name__, "message": str(error)[:4096]})
        raise
    finally:
        state["updated_at"] = now()
        if admitted:
            record(state_path, state)
        for number, handler in previous_handlers.items():
            signal.signal(number, handler)
        os.close(owner)
