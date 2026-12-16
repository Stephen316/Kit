# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import os
import re
import sqlite3
import subprocess
import time
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from shutil import which

from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
from CodexAdvice.AdviceOptions import AdviceOptions
from CodexAdvice.Suggest import request_advice, unique_object
from NativeAcceptance.Records import ReadBytes
from Records import bounded, canonical, digest
from Sessions import write_private


REASONS = {
    "ambiguous": "Multiple byte-field interpretations agree with the available measurements.",
    "unresolved": "Deterministic searches could not locate a unique operation field.",
    "refuted": "Independent measurements contradicted the candidate interpretation.",
    "insufficient_discrimination": "The captured variations do not distinguish competing field interpretations.",
    "needs-distinguishing-evidence": "Known operation effects still lack a discriminating control.",
}
QUESTIONS = {
    "dimension": "Which encoding or ownership rule could explain this measured driving dimension, and which edit would falsify it?",
    "operation": "Which single reproducible native CAD control best distinguishes explanations for this field?",
    "reference": "Which single native CAD control distinguishes stored selection identity from geometric coincidence?",
}
PROBES = {"discovery_cases", "holdout_cases", "varied_fields", "candidate_count"}


def Outcome(status, **details):
    return {"status": status, "verified_rule": False, **details}


def VerifyFinding(finding, folder):
    try:
        reason, feature, evidence = (finding[key] for key in ("reason", "feature", "evidence_sha256"))
        evidence_name = finding["evidence_path"]
        if not isinstance(evidence_name, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,150}\.json", evidence_name):
            return None
        if (
            finding.get("status") != "held"
            or finding.get("deterministic_exhausted") is not True
            or finding.get("native_exhausted") is not True
            or reason not in REASONS
            or feature not in KRecipeBuilders
            or "solidworks" not in KRecipeBuilders[feature]["applications"]
            or not re.fullmatch(r"[0-9a-f]{64}", evidence)
        ):
            return None
        source = folder / evidence_name
        if source.resolve(strict=True) != source:
            return None
        data = ReadBytes(source, 256 * 1024)
        if sha256(data).hexdigest() != evidence:
            return None
        report = json.loads(data, object_pairs_hook=unique_object)
        keys = ("status", "reason", "feature", "deterministic_exhausted", "native_exhausted")
        if not isinstance(report, dict) or any(
            report.get(key) != finding[key] or type(report.get(key)) is not type(finding[key]) for key in keys
        ):
            return None
        kind = report.get("field_kind", "operation")
        if kind not in QUESTIONS or kind != finding.get("field_kind", "operation"):
            return None
        counts = report.get("counts", {})
        if not isinstance(counts, dict):
            return None
        safe = {
            key: bounded(counts[key], 0, 1000000)
            for key in sorted(PROBES)
            if key in counts
        }
        # A missing receipt roster provides no observations for the model to discriminate.
        if safe.get("discovery_cases", 0) < 1:
            return None
        if reason == "ambiguous" and safe.get("candidate_count", 0) < 2:
            return None
        if reason == "refuted" and safe.get("holdout_cases", 0) < 1:
            return None
        return source, safe, kind
    except (OSError, KeyError, TypeError, ValueError):
        return None


def Reserve(ledger, key, evidence, budget):
    with closing(sqlite3.connect(ledger, timeout=3)) as db:
        with db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS allowance (name TEXT PRIMARY KEY, calls INTEGER NOT NULL)")
            db.execute(
                "CREATE TABLE IF NOT EXISTS attempts "
                "(key TEXT PRIMARY KEY, evidence TEXT NOT NULL, started INTEGER NOT NULL, result TEXT)"
            )
            previous = db.execute("SELECT result FROM attempts WHERE key = ?", (key,)).fetchone()
            if previous is not None:
                return json.loads(previous[0]) if previous[0] else Outcome("already_claimed", request=key)
            db.execute("INSERT OR IGNORE INTO allowance VALUES ('provider', ?)", (budget,))
            original = db.execute("SELECT calls FROM allowance WHERE name = 'provider'").fetchone()[0]
            total, pending = db.execute("SELECT COUNT(*), COUNT(*) - COUNT(result) FROM attempts").fetchone()
            if pending:
                return Outcome("provider_busy")
            if total >= min(original, budget):
                return Outcome("budget_exhausted")
            db.execute("INSERT INTO attempts VALUES (?, ?, ?, NULL)", (key, evidence, int(time.time())))
    return None


def Finish(ledger, key, result):
    with closing(sqlite3.connect(ledger, timeout=3)) as db:
        with db:
            updated = db.execute(
                "UPDATE attempts SET result = ? WHERE key = ? AND result IS NULL",
                (canonical(result), key),
            )
            if updated.rowcount != 1:
                raise ValueError("advice reservation changed")


def Advise(config: Path, folder: Path, finding: dict, *, current=None):
    # The long-lived config directory owns one cumulative budget across evidence epochs.
    config = config.absolute()
    folder = folder.resolve(strict=True)
    raw = ReadBytes(config, 64 * 1024)
    settings = json.loads(raw, object_pairs_hook=unique_object)
    advice = settings.get("advice")
    if advice is None or advice is False:
        return Outcome("disabled")
    verified = VerifyFinding(finding, folder)
    if verified is None:
        return Outcome("insufficient_evidence")
    source, counts, kind = verified
    if not isinstance(advice, dict) or set(advice) != {"provider", "auth", "model", "max_calls"}:
        raise ValueError("advice requires explicit provider, auth, model and max_calls")
    if (
        advice["provider"] != "codex"
        or advice["auth"] not in ("login", "api")
        or advice["model"] not in ("gpt-6.1-sol", "gpt-6.1-terra", "gpt-6.2-sol")
    ):
        raise ValueError("invalid research advice provider")
    budget = bounded(advice["max_calls"], 1, 256)
    executable = which("codex")
    if not executable:
        return Outcome("provider_unavailable")
    executable = Path(executable).resolve(strict=True)
    if os.name == "nt" and executable.suffix.casefold() != ".exe":
        return Outcome("provider_unavailable")
    if advice["auth"] == "api" and not any(os.environ.get(key) for key in ("CODEX_API_KEY", "OPENAI_API_KEY")):
        return Outcome("provider_unavailable")
    evidence = finding["evidence_sha256"]
    feature, reason = finding["feature"], finding["reason"]
    key = digest({"version": 1, "feature": feature, "reason": reason, "evidence": evidence})
    guard = config.parent / "Status.json"
    guard_state = ReadBytes(guard, 16 * 1024 * 1024) if guard.exists() else None

    def Current():
        try:
            if current is not None:
                current()
            return (
                not (config.parent / "Stop.json").exists()
                and ReadBytes(config, 64 * 1024) == raw
                and (ReadBytes(guard, 16 * 1024 * 1024) if guard.exists() else None) == guard_state
                and source.resolve(strict=True) == source
                and sha256(ReadBytes(source, 256 * 1024)).hexdigest() == evidence
            )
        except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError):
            return False

    if not Current():
        return Outcome("stale")
    ledger = config.parent / "ResearchAdvice.sqlite3"
    if ledger.resolve() != ledger or ledger.is_symlink():
        raise ValueError("advice ledger must stay in the trusted configuration directory")
    previous = Reserve(ledger, key, evidence, budget)
    if previous is not None:
        if previous["status"] == "proposal" and not Current():
            return Outcome("stale", request=key)
        return previous
    destination = folder / ("Advice-" + key)
    destination.mkdir(mode=0o700)
    write_private(destination / "Request.json", {
        "request": key, "evidence": evidence, "provider": "codex",
        "model": advice["model"], "effort": "medium", "counts": counts,
    })
    packet = {
        "model": advice["model"],
        "question": QUESTIONS[kind] + " Describe a measurement. Omit executable code, external dependencies and file access.",
        "discovery_summary": f"Public SOLIDWORKS catalogue recipe: {feature}. {REASONS[reason]} "
                             f"Deterministic evidence counts: {canonical(counts)}.",
    }
    options = AdviceOptions("codex", advice["auth"], advice["model"], 1)
    attempts = []
    suggestion = request_advice(
        str(executable), packet, attempts, 90, destination, Current, ("medium",), options,
    )
    still_current = Current()
    result = Outcome(
        "stale" if not still_current else "proposal" if suggestion else "no_proposal",
        request=key, evidence=evidence, attempts=attempts,
        proposal=suggestion if still_current else None,
    )
    write_private(destination / "Advice.json", result)
    Finish(ledger, key, result)
    return result
