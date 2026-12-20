import json
import os
import re
import tempfile
import time
from hashlib import sha256


FAILURES = {"held", "partial", "exhausted", "rejected", "crashed"}
RULES = (
    ("enum value", r"\benum\b|\bsw\w+(?:_e|_t)\b|invalid (?:selection )?(?:mark|type code)"),
    ("API argument shape", r"DISP_E_(?:TYPEMISMATCH|BADPARAMCOUNT)|0x8002000[5e]|0x80070057|E_INVALIDARG|argument(?:s| shape| count| type)|parameter count|type mismatch|SAFEARRAY|RuntimeBinderException"),
    ("API entry point crash", r"AccessViolationException|SEHException|0xc0000005|entry point|native crash|faulting (?:module|method)"),
    ("checker lookup or shape", r"native reading shape|Check\w+\.py|KeyError|IndexError|StopIteration|checker|roster"),
    ("measurement source", r"measurement|native fact|native report exposes|parameter.bindings|readback"),
    ("reader structure", r"reader|decode|bound scalar|scalar not read|validation mismatch|feature tree|feature owner|graph[.]parents"),
    ("capture infrastructure", r"\b(?:charged|budget|allowance|timeout|exhausted|orphan)\b|timed out|owned process|\b(?:desktop|cleanup|worker|batch)\b"),
)
MEMBER = re.compile(
    r'(?:API(?: member)?|builder(?: helper)?|member)\s*[:=]\s*["\']?([\w.]+)'
    r'|\bat\s+((?:SolidWorks\.Interop\.\w+\.|\w+(?:\.\w+)*\.)\w+)\('
    r'|\b((?:FeatureManager|SketchManager|ModelDocExtension|I\w+Doc\d*)\.\w+)\b'
    r'|File "[^"]+Check\w+\.py", line \d+, in (\w+)',
    re.I,
)


def Read(path, default=None):
    try:
        return json.loads(path.read_bytes())
    except FileNotFoundError:
        return default


def Publish(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = stream.name
        stream.write(data.encode())
    try:
        for attempt in range(20):
            try:
                os.replace(temporary, path)
                return
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(0.1)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def Identity(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:24]


def Classify(message, stack, stage):
    details = message + "\n" + (stack or "")
    # Native stack signatures such as IFeature Owner can match decoder terminology.
    rules = RULES
    if stage == "capture":
        rules = (*RULES, ("measurement source", r"geometry unavailable"))
    classification = next((name for name, pattern in rules
                           if not (stage in {"capture", "charge"} and name == "reader structure")
                           and re.search(pattern, details, re.I)),
                          {"read": "reader structure", "structure": "reader structure",
                           "learn": "reader structure", "charge": "capture infrastructure"}.get(stage, "unknown"))
    members = [next(x for x in match.groups() if x) for match in MEMBER.finditer(details)]
    member = next((name for name in members if name.startswith(("SolidWorks.Interop.", "FeatureManager.", "SketchManager.", "ModelDocExtension."))), None)
    if not member:
        wrappers = {"Check", "CheckSolidReads", "BuildProgram", "BuildCase", "ProgramFirst", "ProgramSecond",
                    "RunConfigured", "RunBatch", "RunRetainedBatch", "<module>"}
        member = next((name for name in members if not name.startswith(("System.", "Microsoft.", "CallSite."))
                       and name.rsplit(".", 1)[-1] not in wrappers), None)
    return classification, member


def Latest(paths):
    return max(paths, key=lambda path: (path.stat().st_mtime_ns, str(path)), default=None)


def NativeFolders(output, cache=None, stop=None):
    folders = {}
    seen = {}
    for path in (output / "Batches").glob("*/Native/Case*/ConfiguredCase.json"):
        if stop is not None and stop.exists():
            return None
        try:
            stamp = path.stat()
            key = (path, stamp.st_dev, stamp.st_ino, stamp.st_mtime_ns, stamp.st_size)
            recipe = cache.get(key) if cache is not None else None
            if recipe is None:
                case = Read(path)
                if not case:
                    continue
                recipe = case["recipe"]
            folders.setdefault(recipe, []).append(path.parent)
            seen[key] = recipe
        except (OSError, ValueError, KeyError, TypeError):
            continue
    if stop is not None and stop.exists():
        return None
    if cache is not None:
        cache.clear()
        cache.update(seen)
    return folders


def NativeFailure(case_folder):
    if case_folder is None:
        return None, None
    paths = sorted(case_folder.glob("*-timings.json"), key=lambda path: path.stat().st_mtime_ns, reverse=True)
    for path in paths:
        try:
            timing = Read(path, {})
        except ValueError:
            continue
        if not isinstance(timing, dict):
            continue
        if timing.get("completed") is False and timing.get("failure"):
            return timing.get("failed_stage"), timing["failure"]
    return None, None


def Ticket(db, scope, recipe, plan, result, folders):
    output = scope["output"]
    folder = output / "Captures" / recipe
    receipts = list(folder.glob("*.json"))
    roles = result.get("roles") or {}
    selected = [p for p in receipts if p.stem in roles]
    if result["status"] == "crashed" and roles:
        receipts = selected
    receipt = Latest(selected or receipts)
    report = Read(receipt, {}) if receipt else {}
    native = report.get("repair_evidence", {})
    candidates = folders.get(recipe, [])
    wanted = report.get("case") or next((case for case in roles.values() if isinstance(case, dict)), None)
    if wanted:
        from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

        try:
            wanted = ValidateSolid(wanted)
        except (ValueError, KeyError, TypeError):
            pass
        candidates = [p for p in candidates if Read(p / "ConfiguredCase.json") == wanted]
    else:
        candidates = [p for p in candidates if isinstance(row := Read(p / "ConfiguredCase.json"), dict)
                      and row.get("recipe") == recipe]
    case_folder = Latest(candidates)
    files = case_folder / recipe if case_folder else None
    measurement = native.get("measurements")
    if not measurement and files and (files / "measurements.json").is_file():
        measurement = str(files / "measurements.json")
    native_receipt = native.get("receipt")
    if not native_receipt and files and (files / "receipt.json").is_file():
        native_receipt = str(files / "receipt.json")
    checker = native.get("checker")
    if not checker and case_folder and (case_folder / "Checker.json").is_file():
        checker = str(case_folder / "Checker.json")
    fields = [f["reason"] for f in result.get("fields", {}).values() if f.get("reason")]
    message = str(result.get("reason") or "; ".join(sorted(set(fields))) or result["status"])
    stage, native_stack = NativeFailure(case_folder) if result["stage"] in ("capture", "charge") else (None, None)
    traces = [result.get("traceback"), native.get("traceback"), native_stack]
    traces.extend(f.get("traceback") for f in result.get("fields", {}).values())
    stack = "\n".join(dict.fromkeys(trace for trace in traces if trace)) or None
    classification, member = Classify(message, stack, result["stage"])
    history = [dict(zip(("role", "request", "status", "charged", "retired"), row)) for row in
               db.execute("select role,request,status,charged,retired from retired where recipe=? order by retired,role", (recipe,))]
    case = report.get("case") or (Read(case_folder / "ConfiguredCase.json") if case_folder else None)
    cases = plan.get("cases", {})
    ticket = dict(recipe=recipe, case=case or next(iter(cases.values()), plan.get("case", {"recipe": recipe})),
                  cases=cases, stage=result["stage"], native_stage=stage, status=result["status"], message=message, traceback=stack,
                  receipt=str(receipt) if receipt else native_receipt, native_receipt=native_receipt,
                  measurements=measurement, checker_output=checker, retired_attempts=history,
                  capture_tools=scope["tools"], owner_commit=scope["revision"],
                  reader_commit=scope["settings"]["reader_revision"], **{"class": classification, "member": member})
    if result.get("training_contrast"):
        ticket["training_contrast"] = result["training_contrast"]
    ticket["id"] = Identity(ticket)
    Publish(output / "Repairs" / recipe / "Ticket.json", ticket)
    return ticket


def Tickets(db, scope, plans, results):
    repairs = scope["output"] / "Repairs"
    failures = {recipe: result for recipe, result in results.items() if result["status"] in FAILURES}
    stop = scope["output"] / "Stop.json"
    if stop.exists():
        return False
    folders = NativeFolders(scope["output"], scope.setdefault("case_index", {}), stop) if failures else {}
    if folders is None or stop.exists():
        return False
    tickets, groups, errors = {}, {}, {}
    owner_holds = {}
    for recipe, result in failures.items():
        try:
            fields = result.get("fields") or {}
            relation = fields.get("sketch.pattern_relation")
            if (result["status"] == "partial" and relation and relation.get("status") == "held"
                    and all(field.get("status") in ("qualified", "read") for name, field in fields.items()
                            if name != "sketch.pattern_relation")):
                owner_holds[recipe] = relation
                continue
            ticket = Ticket(db, scope, recipe, plans[recipe], result, folders)
        except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError) as exc:
            import traceback
            errors[recipe] = dict(error=str(exc), traceback=traceback.format_exc())
            continue
        tickets[recipe] = ticket["id"]
        if ticket["member"]:
            key = (ticket["class"], ticket["member"], ticket["owner_commit"], ticket["reader_commit"])
            groups.setdefault(key, []).append(ticket)
    classes = []
    for (classification, member, owner, reader), rows in sorted(groups.items()):
        if len(rows) < 2:
            continue
        recipes = {row["recipe"]: row["id"] for row in rows}
        identity = Identity(recipes)
        path = repairs / "Classes" / identity / "Ticket.json"
        Publish(path, dict(id=identity, recipes=recipes, tickets=rows, owner_commit=owner,
                           reader_commit=reader, member=member, **{"class": classification}))
        classes.append(identity)
    Publish(repairs / "TicketErrors.json", dict(revision=scope["revision"], errors=errors))
    Publish(repairs / "Classes.json", dict(tickets=tickets, classes=classes, owner_holds=owner_holds))
    return True
