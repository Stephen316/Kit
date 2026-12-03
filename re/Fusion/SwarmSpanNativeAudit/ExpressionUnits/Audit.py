import argparse
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parent
REVISION = "f687ee452c79f863b7e4771d640e406b3acdc69e"
FUSION = "re/Fusion/"
CAPTURES = {
    "offset_initial": "OffsetStart20261127/Capture.json",
    "offset_expansion": "OffsetStart20261127/Expansion/Capture.json",
    "independent_draft": "TwoSidedDraft20261127/Capture.json",
    "unequal_axis": "UnequalAxis20261127/Capture.json",
}
CIRCULAR = "Reconstruction/CircularSpans/Manifest.json"
RECOVERY = "LocalOracle/CircularSpanLifecycle/HeldOutAgainstRecovery.json"
ORIGINAL = "LocalOracle/CircularSpanLifecycle/RoundedAgainstDistance.json"
RAW_ROOTS = ("NativeRaw", "NativeHeldOutAgainstRecovery", "NativeHeldOutFlip")
PLAIN = re.compile(r"(-?[0-9]+(?:\.[0-9]+)?) mm")
PARENTHESIS = re.compile(r"-\( ([0-9]+(?:\.[0-9]+)?) mm \)")
EXPONENT = re.compile(r"(?:\d|\.)[eE][+-]?\d")
OTHER_UNIT = re.compile(r"\b(cm|in|inch|inches)\b", re.IGNORECASE)


def digest(raw):
    return sha256(raw).hexdigest()


def git_blob(repo, path):
    return subprocess.check_output(
        ["git", "-C", str(repo), "--no-replace-objects", "show", f"{REVISION}:{FUSION}{path}"]
    )


def raw_pair(path):
    raw_wire = path.read_bytes()
    transport_wire = path.with_name("Transport.json").read_bytes()
    transport = json.loads(transport_wire)
    if transport.get("raw_sha256") != digest(raw_wire):
        raise ValueError(f"Native stage lacks matching raw digest: {path.name}")
    raw = json.loads(raw_wire)
    assert raw["application_build"] == "2706.1.17"
    assert raw["pid"] == transport["pid"] and raw["status"] == transport["measurement_status"]
    return raw, {"raw_sha256": digest(raw_wire), "transport_sha256": digest(transport_wire)}


def input_inventory(repo, evidence):
    corpus = {
        path: digest(git_blob(repo, path))
        for path in (CIRCULAR, RECOVERY, ORIGINAL, *CAPTURES.values())
    }
    native = {}
    for group in RAW_ROOTS:
        for path in sorted((evidence / group).rglob("NativeStage.json")):
            _, hashes = raw_pair(path)
            native[path.relative_to(evidence).as_posix()] = hashes
    return {"git_revision": REVISION, "corpus": corpus, "native": native}


def read_corpus(repo, path, pins):
    raw = git_blob(repo, path)
    assert digest(raw) == pins["corpus"][path]
    return json.loads(raw)


def holdout(case):
    return case.casefold().startswith(("holdout", "heldout"))


def native_rows(repo, evidence, pins):
    for group, path in CAPTURES.items():
        capture = read_corpus(repo, path, pins)
        for case in capture["cases"]:
            for observation in case.get("observations", ()):
                yield from locate(group, case["id"], observation["stage"], path,
                                  observation["value"]["parameters"], holdout(case["id"]), "captured")
    manifest = read_corpus(repo, CIRCULAR, pins)
    for case in manifest["samples"]:
        yield from locate("circular_" + case["group"].casefold(), case["name"], "source", CIRCULAR,
                          case["observed"]["parameters"], holdout(case["group"]), "captured")
    for path, hashes in pins["native"].items():
        source = evidence / path
        assert source.resolve().is_relative_to(evidence)
        raw, actual = raw_pair(source)
        assert hashes == actual
        case = raw["case"]
        group = path.split("/", 1)[0]
        for stage, observation in raw["observations"].items():
            yield from locate(group, case, raw["stage"] + "/" + stage, path,
                              observation["parameters"], holdout(case), raw["status"])


def locate(group, case, stage, source, parameters, held_out, status):
    for param in parameters:
        yield {"asset_group": group, "case": case, "stage": stage, "source": source,
               "held_out": held_out, "stage_status": status, **param}


def syntax(row):
    expression = row["expression"]
    if row["unit"] in ("in", "cm", "inch", "inches") or OTHER_UNIT.search(expression):
        return "alternate_units", None
    if EXPONENT.search(expression):
        return "exponent", None
    if row["unit"] != "mm":
        return "other_display_unit", None
    if match := PLAIN.fullmatch(expression):
        text = match[1]
        return ("plain_negative" if text.startswith("-") else "plain_unsigned"), text
    if match := PARENTHESIS.fullmatch(expression):
        return "parenthesized_negative", "-" + match[1]
    if re.search(r"\s\s|^\s|\s$|\(", expression):
        return "alternate_whitespace_or_parentheses", None
    return "other_length_syntax", None


def classify(rows):
    totals = Counter()
    counts = defaultdict(Counter)
    examples = {}
    formulas = defaultdict(Counter)
    lexical = defaultdict(Counter)
    discriminators = {}
    expressions = defaultdict(dict)
    conflicts = []
    literal_rows = []
    for row in rows:
        group = row["asset_group"]
        category, text = syntax(row)
        counts[group][category] += 1
        totals[category] += 1
        examples.setdefault(category, row)
        if text is None:
            continue
        value = row["value"]
        assert type(value) in (float, int) and math.isfinite(value)
        binary = float(value).hex()
        predictions = {
            "binary64_multiply": (float(text) * 0.1).hex(),
            "binary64_divide": (float(text) / 10).hex(),
            "decimal_to_binary64": float(Decimal(text) / 10).hex(),
        }
        witness = {**row, "syntax": category, "literal": text, "actual_cm_binary64": binary,
                   "predicted_cm_binary64": predictions}
        literal_rows.append(witness)
        expressions[row["expression"]].setdefault(binary, witness)
        lexical[category]["tested"] += 1
        if predictions["binary64_multiply"] != predictions["binary64_divide"]:
            lexical[category]["multiply_vs_divide_discriminators"] += 1
            discriminators.setdefault(category, witness)
        for name, result in predictions.items():
            if result == binary:
                formulas[group][name] += 1
                formulas["all"][name] += 1
        formulas[group]["tested"] += 1
        formulas["all"]["tested"] += 1
        formulas[group]["held_out"] += row["held_out"]
        formulas["all"]["held_out"] += row["held_out"]
        if row["stage_status"] == "failed":
            formulas[group]["failed_stage_rows"] += 1
            formulas["all"]["failed_stage_rows"] += 1
        if predictions["binary64_multiply"] != binary:
            conflicts.append(witness)
    return {
        "formula_counts": dict(formulas), "syntax_counts": dict(counts), "syntax_totals": dict(totals),
        "syntax_examples": examples, "multiply_counterexamples": conflicts,
        "lexical_discriminators": dict(lexical), "discriminator_examples": discriminators,
        "unique_literal_spellings": len(expressions),
        "same_expression_value_conflicts": {expression: values for expression, values in expressions.items()
                                             if len(values) > 1},
        "discriminating_multiply_vs_divide": sum(row["predicted_cm_binary64"]["binary64_multiply"]
                                                != row["predicted_cm_binary64"]["binary64_divide"]
                                                for row in literal_rows),
        "held_out_discriminators": sum(row["held_out"] and row["predicted_cm_binary64"]["binary64_multiply"]
                                      != row["predicted_cm_binary64"]["binary64_divide"] for row in literal_rows),
        "literal_row_digest": digest(result_bytes(literal_rows)),
    }


def focused(repo, evidence, pins):
    public = read_corpus(repo, RECOVERY, pins)
    original = read_corpus(repo, ORIGINAL, pins)
    raw_stages = {item["raw_sha256"] for item in public["native_stages"]}
    pinned = {record["raw_sha256"] for path, record in pins["native"].items()
              if path.startswith("NativeHeldOutAgainstRecovery/")}
    assert raw_stages == pinned
    witnesses = []
    for probe in ("Probe1", "Probe2"):
        root = f"NativeHeldOutAgainstRecovery/{public['case']}/{probe}/Candidate/NativeStage.json"
        raw, hashes = raw_pair(evidence / root)
        assert pins["native"][root] == hashes and raw["input_sha256"] == public["candidate_sha256"]
        for phase in ("opened", "rebuilt", "edited", "restored"):
            obs = raw["observations"][phase]
            (against,) = (parameter for parameter in obs["parameters"] if parameter["role"] == "AgainstDistance")
            cap = obs["bodies"][0]["min_cm"][2]
            witnesses.append({
                "probe": probe, "stage": phase, "file": root, "raw_sha256": hashes["raw_sha256"],
                "expression": against["expression"], "api_value_cm": against["value"],
                "api_cm_binary64": against["value"].hex(), "cap_min_cm": cap,
                "cap_cm_binary64": cap.hex(), "cap_equals_negative_live_driver": cap == -against["value"],
            })
    differences = public["common_exact_graph_differences"]
    cm = float("12.625") * 0.1
    for difference in differences:
        sign = 1 if difference["pointer"].startswith("/parameters/") else -1
        assert difference["expected_binary64"] == (sign * 12.625).hex()
        assert difference["actual_binary64"] == (sign * (cm * 10)).hex()
    return {"candidate_sha256": public["candidate_sha256"], "recovery_summary_sha256": pins["corpus"][RECOVERY],
            "original_summary_sha256": pins["corpus"][ORIGINAL],
            "original_candidate_sha256": original["candidate_sha256"],
            "native_driver_and_cap": witnesses, "unchanged_exact_graph_differences": differences}


def result_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()


def run(args):
    if args.freeze:
        return input_inventory(args.repository, args.evidence)
    pins = json.loads((ROOT / "Inputs.json").read_bytes())
    assert pins["git_revision"] == REVISION
    rows = list(native_rows(args.repository, args.evidence, pins))
    return {"input_inventory_sha256": digest((ROOT / "Inputs.json").read_bytes()),
            "git_revision": REVISION, "source_pins": pins["corpus"], "native_stage_count": len(pins["native"]),
            "observation_count": len(rows), **classify(rows), "held_out_recovery": focused(args.repository, args.evidence, pins),
            "new_production_rule": False, "native_qualification": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare retained Fusion literal length observations bit for bit.")
    for name in ("repository", "evidence"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    import sys

    sys.stdout.buffer.write(result_bytes(run(args)))
