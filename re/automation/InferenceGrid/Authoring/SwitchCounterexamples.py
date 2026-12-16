# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from OperationFields import Require
from Records import digest


def ValidateGroups(groups, build):
    checkpoints, sources = set(), set()
    for samples in groups:
        Require(len(samples) >= 3, "insufficient counterexample controls")
        checkpoint, = {s["checkpoint"] for s in samples}
        Require(checkpoint not in checkpoints, "repeated counterexample checkpoint")
        checkpoints.add(checkpoint)
        for sample in samples:
            Require(sample["build"] == build, "wrong counterexample build")
            Require(sample["source"] not in sources, "repeated counterexample archive")
            sources.add(sample["source"])


def Compare(step, sample, gap, build, predict):
    Require(sample["build"] == build, "wrong counterexample build")
    feature = sample["inputs"][gap["owner"]]
    Require(feature["scope"] == gap["scope"], "wrong counterexample owner")
    expected = sample["truth"][gap["owner"]][gap["field"]]
    Require(type(expected) is bool, "invalid counterexample observation")
    try:
        value = predict(step, feature)
    except (ValueError, KeyError, IndexError):
        return False, "rejected"
    return value is expected, str(value)


def Rank(alternatives, groups, gap, build, predict):
    ranked = []
    for samples in groups:
        Require(samples, "empty counterexample case")
        survivors = []
        signatures = set()
        for step in alternatives:
            checks = [Compare(step, sample, gap, build, predict) for sample in samples]
            signatures.add(tuple(value for _, value in checks))
            if all(matches for matches, _ in checks):
                survivors.append(step)
        identity = digest(sorted((s["checkpoint"], s["source"]) for s in samples))
        ranked.append(dict(identity=identity, eliminated=len(alternatives)-len(survivors),
                           partitions=len(signatures), survivors=survivors,
                           sources=sorted(s["source"] for s in samples),
                           checkpoints=sorted({s["checkpoint"] for s in samples})))
    return sorted(ranked, key=lambda item: (-item["eliminated"], -item["partitions"], item["identity"]))


def Resolve(rule, held, groups, predict):
    rule = dict(rule, rules=dict(rule["rules"]))
    held = {key:dict(gap) for key,gap in held.items()}
    history = []
    for key, gap in held.items():
        alternatives = list(gap["alternatives"])
        while alternatives:
            ranked = Rank(alternatives, groups, gap, rule["build"], predict)
            if not ranked or not ranked[0]["eliminated"]:
                break
            selected = ranked[0]
            history.append(dict(field=key, before=len(alternatives), after=len(selected["survivors"]),
                                **{k:v for k,v in selected.items() if k != "survivors"}))
            alternatives = selected["survivors"]
        if len(alternatives) == 1:
            rule["rules"][key] = dict(step=alternatives[0], owner=gap["owner"],
                                     field=gap["field"], scope=gap["scope"])
        else:
            gap.update(reason="ambiguous" if alternatives else "refuted", candidates=len(alternatives),
                       alternatives=alternatives, discovery_exhausted=True,
                       next_action="independent operation toggle and nuisance edit" if alternatives else
                                   "recover a new candidate from loader evidence")
    held = {key:gap for key,gap in held.items() if key not in rule["rules"]}
    return rule, held, history
