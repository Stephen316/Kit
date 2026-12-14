import argparse
import json
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]


def automatic_arguments(arguments):
    defaults = {
        "--workers": "6", "--builder-workers": "1", "--batch-size": "24",
        "--files-per-builder": "12", "--files-per-editor": "16", "--files-per-reopen": "24",
        "--writer-workers": "24", "--comparison-workers": "32", "--launch-offset": "1",
        "--attempts": "3", "--native-schedule": "phased",
        "--preparation-schedule": "streamed", "--source-cache": "on",
    }
    supplied = {value.split("=", 1)[0] for value in arguments}
    result = list(arguments)
    for option, value in defaults.items():
        if option not in supplied:
            result.extend((option, value))
    if "--record-recovery" not in supplied and "--retry-from" not in supplied:
        result.append("--record-recovery")
    return result


def invoke(root, arguments):
    from EncoderRoundTrip.Command import main as command
    return command(["--root", str(root), "solidworks-batch", *automatic_arguments(arguments)])


def revision(root):
    return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description="SOLIDWORKS reader/writer batches with automatic native scheduling", allow_abbrev=False)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--programme", action="store_true", help="advance catalogue pending cases in automatic hour-sized chunks")
    parser.add_argument("--offline", action="store_true", help="run catalogue research without automatic native authoring")
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--codex-repair", type=Path, help="authorize grouped Codex proposals and offline saved-file checks using this profile")
    parser.add_argument("--capture-priority", action="store_true", help="keep ready native chunks running while sealed failures are repaired independently")
    parser.add_argument("--tooling-repair", action="store_true", help="authorize isolated reader-tooling repair and saved-evidence replay within the shared repair call limit")
    parser.add_argument("--native-root", type=Path, help="explicit original native checkout when resuming under a newer capture-priority controller")
    parser.add_argument("--admit-controller", type=Path, help="private exact controller-only checkpoint admission descriptor")
    parser.add_argument("--admission-sha256", help="exact admission descriptor byte digest")
    parser.add_argument("--repair-source", type=Path, help="retained catalogue to repair alongside native work")
    parser.add_argument("--repair-state", type=Path, help="existing repair evidence and cumulative call reservations to retain")
    parser.add_argument("--repair-saved", type=Path, help="repair an existing CatalogueResult.json without starting SOLIDWORKS")
    parser.add_argument("--chunk-seconds", type=int, default=3600)
    parser.add_argument("--chunk-cases", type=int, default=60, help="maximum catalogue cases admitted per chunk")
    parser.add_argument("--max-seconds", type=int, help="legacy budget cap applied to the chunk target")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pause", action="store_true")
    mode.add_argument("--stop", action="store_true")
    mode.add_argument("--resume", action="store_true")
    options, arguments = parser.parse_known_args(argv)
    supplied_modes = {value.partition("=")[0] for value in arguments}
    if not options.offline and not options.repair_saved and not supplied_modes.intersection({"--source", "--template", "--depth-mm", "--retry-from"}):
        if not (options.resume or options.pause or options.stop):
            options.capture_priority = True
        elif options.directory is not None and (options.directory / "CapturePriorityController.json").is_file():
            options.capture_priority = True
    if options.max_seconds is not None:
        options.chunk_seconds = min(options.chunk_seconds, options.max_seconds)
    try:
        if bool(options.admit_controller) != bool(options.admission_sha256):
            raise ValueError("controller admission needs its descriptor and exact digest")
        root = options.root.resolve(strict=True)
        if root != ROOT:
            raise ValueError("root must identify this programme checkout")
        if not (options.pause or options.stop):
            from RuntimeMetadata import require_metadata
            require_metadata(root)
        native_root = root
        if options.native_root is not None:
            if not options.capture_priority or not (options.resume or options.pause or options.stop):
                raise ValueError("--native-root requires capture priority and an existing programme control")
            native_root = options.native_root.resolve(strict=True)
        if options.capture_priority and (options.repair_saved or options.offline):
            raise ValueError("capture priority requires the native catalogue programme")
        repair_context = None
        if options.repair_source is not None or options.repair_state is not None:
            if not options.capture_priority:
                raise ValueError("independent repair sources and state require --capture-priority")
            from GapRepair.Host import pin_saved_catalogue
            from InferenceGrid.BuilderDevelopment.Generation.GenerationPaths import CheckComponents
            repair_context = {}
            if options.repair_source is not None:
                repair_context["source"] = pin_saved_catalogue(str(options.repair_source.resolve(strict=True)))
            if options.repair_state is not None:
                repair_context["state"] = str(CheckComponents(options.repair_state.resolve(strict=True)))
                if not Path(repair_context["state"]).is_dir():
                    raise ValueError("repair state must identify the retained repair directory")
        if options.offline and options.resume:
            raise ValueError("--offline cannot be used with --resume; resume uses the saved programme mode")
        if options.tooling_repair:
            if not options.capture_priority or options.pause or options.stop:
                raise ValueError("tooling repair requires an active capture-priority programme")
            repair_context = {**(repair_context or {}), "tooling": True}
        supplied = {value.partition("=")[0] for value in arguments}
        catalogue_mode = not supplied.intersection({"--source", "--template", "--depth-mm", "--retry-from"})
        if options.capture_priority and not catalogue_mode:
            raise ValueError("capture priority requires catalogue evidence work")
        repair = None
        saved = None
        if options.codex_repair:
            from GapRepair.Run import read_profile
            repair = read_profile(options.codex_repair)
            if not catalogue_mode or options.pause or options.stop:
                raise ValueError("specify the repair profile when starting a catalogue or replaying saved results")
        elif catalogue_mode and not (options.pause or options.stop) and (options.repair_saved or not options.resume):
            from GapRepair.Host import standing_profile
            repair, saved = standing_profile()
        if options.repair_saved:
            if repair is None or options.directory is None or options.pause or options.stop or arguments:
                raise ValueError("--repair-saved requires --codex-repair and a new --directory")
            from CatalogueReplay import METADATA_LIMIT, json_bytes, read_file, sha256
            from GapRepair.Run import process
            from ApplicationWorkers.ApplicationProtocol import write_new
            catalogue = options.repair_saved.resolve(strict=True)
            directory = options.directory.resolve()
            if directory.is_relative_to(catalogue.parent) or directory.is_relative_to(root):
                raise ValueError("repair output must be outside the saved catalogue and source checkout")
            catalogue_hash = sha256(read_file(catalogue, METADATA_LIMIT))
            base = revision(root)
            key = {"source": str(catalogue), "catalogue_sha256": catalogue_hash,
                   "base": base, "profile": {k: v for k, v in repair.items() if k != "max_calls"}}
            receipt = directory / "SavedPlan.json"
            if options.resume:
                if json.loads(read_file(receipt, 128 * 1024)) != key:
                    raise ValueError("saved repair source or profile differs from its original plan")
            else:
                directory.mkdir(mode=0o700)
                write_new(receipt, json_bytes(key))
            result = process(root, catalogue, catalogue_hash, repair, directory, base, lambda: False)
            print(json.dumps(result, sort_keys=True))
            return 0 if result["offline_finished"] else 2
        if options.offline and not catalogue_mode and not options.programme:
            raise ValueError("--offline selects catalogue research and cannot run a native desktop batch")
        if options.offline and supplied.intersection({"--author-samples", "--native-ready", "--solidworks-host", "--native-config"}):
            raise ValueError("--offline cannot request native authoring or native hosts")
        if options.programme or options.resume or options.pause or options.stop or catalogue_mode:
            if not 1 <= options.chunk_seconds <= 3600:
                raise ValueError("a programme requires a 1-3600 second chunk target, leaving time for native work to drain")
            if options.directory is None:
                if options.resume or options.pause or options.stop:
                    raise ValueError("programme controls require the existing --directory")
                output_root = Path.home() / ".kit" / "Runs"
                output_root.mkdir(parents=True, exist_ok=True)
                options.directory = output_root / ("solidworks-" + uuid.uuid4().hex)
            if not (options.resume or options.pause or options.stop) and not supplied.intersection({"--catalogue", "--solidworks-catalogue"}):
                arguments = ["--catalogue", str(root / "re/solidworks/PlannerCatalog/Sources/FeaturePlan.json"), *arguments]
            from EncoderRoundTrip.CatalogueProgramme import main as catalogue_programme
            result = catalogue_programme(native_root, options.directory, options.chunk_seconds, arguments,
                                         options.resume, options.pause, options.stop,
                                         chunk_cases=options.chunk_cases, native_defaults=not options.offline,
                                         repair=repair, saved_catalogue=saved,
                                         capture_priority=options.capture_priority, controller_root=root,
                                         repair_context=repair_context,
                                         controller_admission=(options.admit_controller, options.admission_sha256) if options.admit_controller else None)
            print(json.dumps(result, sort_keys=True))
            return 1 if result["status"] == "failed" else 2 if result["status"] == "blocked" else 0
        return invoke(root, arguments)
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
