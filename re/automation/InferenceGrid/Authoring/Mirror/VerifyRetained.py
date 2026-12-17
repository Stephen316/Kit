# SPDX-License-Identifier: MIT
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [
    str(ROOT / "re/automation"),
    str(ROOT / "re/automation/InferenceGrid/Authoring"),
]
from OperationFields import Require, Retained
from ReplayRetained import Candidates, Pin, SourceKey

SOURCE_ONLY = False


def Audit(event, args):
    if SOURCE_ONLY and (
        event in ("subprocess.Popen", "os.system", "socket.connect", "ctypes.dlopen")
        or event == "import"
        and args[0].split(".")[0] in ("win32com", "pythoncom", "clr", "adsk")
    ):
        raise RuntimeError("offline mirror attempted external runtime access: " + event)


def Offline(function, *args):
    global SOURCE_ONLY
    SOURCE_ONLY = True
    try:
        return function(*args)
    finally:
        SOURCE_ONLY = False


def Observe(raw, reopened):
    from InferenceGrid.Authoring.Mirror.Decode import Decode

    decoded = Offline(Decode, raw)
    Require(decoded == Offline(Decode, raw), "mirror source read is unstable")
    (feature,) = [f for f in reopened["feature_tree"] if f["type"] == "MirrorSolid"]
    Require(
        not feature["suppressed"]
        and not feature["error_code"]
        and not feature["warning"],
        "invalid native mirror control",
    )
    truth = feature["operation"]
    for key in (
        "kind",
        "merge",
        "knit",
        "pattern_body_count",
        "pattern_body_names",
        "plane_owner_name",
    ):
        Require(
            decoded[key] == truth[key] and type(decoded[key]) is type(truth[key]),
            "native mirror mismatch: " + key,
        )
    Require(
        set(feature["parents"])
        == {decoded["source_owner_name"], decoded["plane_owner_name"]}
        and truth["source_body"]["face_owner_names"]
        == [decoded["source_owner_name"]] * 6
        and truth["source_body"]["body_name"] == decoded["pattern_body_names"][0]
        and truth["plane_is_reference"] is True
        and truth["plane_parent_equality"] == 1,
        "native mirror ownership mismatch",
    )
    Require(
        len(truth["transform_array"]) == 16
        and all(
            abs(a - b) < 1e-12
            for a, b in zip(decoded["transform_array"], truth["transform_array"])
        ),
        "native mirror transform differs",
    )
    return dict(
        decoded=decoded,
        comparison="matched",
        seed_width_mm=truth["source_body"]["bounds_mm"][3],
    )


def Main():
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--match", type=Path)
    args = parser.parse_args()
    Require(not args.output.exists(), "use an unused evidence output")
    config = json.loads(args.config.read_bytes())
    sdk = Path(config["reader"]).resolve(strict=True)
    revision = Pin(sdk)
    Require(revision == config["pins"]["reader"], "wrong retained reader revision")
    sys.path.insert(0, str(sdk / "src"))
    import convert

    Require(
        Path(convert.__file__).resolve().is_relative_to(sdk / "src"), "wrong loaded SDK"
    )
    snapshot = args.snapshot.read_bytes()
    requested = None
    if args.match:
        previous = json.loads(args.match.read_bytes())
        Require(
            previous["status"] == "matched" and previous["case_count"] == 18,
            "invalid prior mirror roster",
        )
        requested = {tuple(case["identity"]) for case in previous["cases"]}
    groups, _, pins = Candidates(json.loads(snapshot), requested)
    roster = groups["family:bodytransform:mirror-body"]
    Require(len(roster) == 18, "retained mirror roster changed")
    sources, checkpoints, cases = set(), set(), []
    challenges = []
    sys.addaudithook(Audit)
    for index, row in enumerate(roster):
        if not index:
            from InferenceGrid.Authoring.Mirror.Challenges import Challenges

            def First(raw, reopened):
                sample = Observe(raw, reopened)
                if not challenges:
                    challenges.extend(Offline(Challenges, raw))
                return sample

            samples = Retained(row, observer=First)
        else:
            samples = Retained(row, observer=Observe)
        Require(len(samples) == 4, "mirror capture is incomplete")
        (checkpoint,) = {s["checkpoint"] for s in samples}
        Require(checkpoint not in checkpoints, "duplicate mirror checkpoint")
        checkpoints.add(checkpoint)
        for sample in samples:
            Require(sample["source"] not in sources, "duplicate mirror archive")
            sources.add(sample["source"])
        cases.append(
            dict(
                identity=list(SourceKey(row)),
                role="discovery" if not index else "held_out",
                samples=samples,
            )
        )
        print(
            json.dumps(dict(case=index + 1, archives=len(sources), status="matched")),
            flush=True,
        )
    Require(Pin(sdk) == revision, "retained SDK changed during verification")
    modules = {
        str(p.relative_to(ROOT))
        .replace("\\", "/"): sha256(p.read_bytes().replace(b"\r\n", b"\n"))
        .hexdigest()
        for p in (
            *Path(__file__).parent.glob("*.py"),
            ROOT / "re/automation/InferenceGrid/Authoring/OperationFields.py",
            ROOT / "re/automation/InferenceGrid/Authoring/ReplayRetained.py",
        )
    }
    result = dict(
        status="matched",
        cases=cases,
        case_count=len(cases),
        archive_count=len(sources),
        held_out_cases=len(cases) - 1,
        snapshot=sha256(snapshot).hexdigest(),
        reader_revision=revision,
        modules=modules,
        module_hash_basis="UTF-8 source bytes with CRLF normalized to LF",
        cohort_pins=pins,
        native_calls=0,
        challenges=challenges,
        offline_guard="process launch socket connection dynamic library load and vendor automation import denied during source decode",
        native_acceptance="not_established",
        scope="offline retained single-plane unmerged body mirror recipe",
    )
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True, allow_nan=False)


if __name__ == "__main__":
    Main()
