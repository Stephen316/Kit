# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from OperationFields import Require
from ReplayRetained import Candidates, ReadBytes, ROOT
from RetainedCycle import Clean, Publish
from Records import digest


def Load(path):
    return json.loads(ReadBytes(path))


class Context:
    def __init__(self, path):
        self.path = path.resolve(strict=True)
        self.guard = self.path.parent
        self.config = Load(self.path)
        self.output = Path(self.config["output"]).resolve(strict=True)
        self.reader = Path(self.config["reader"]).resolve(strict=True)
        self.raw = ReadBytes(self.guard / "Status.json")
        self.snapshot = sha256(self.raw).hexdigest()
        state = json.loads(self.raw)
        Require(state.get("reason") == "no eligible progress-qualified successor cohort"
                and state["status"] in ("failed", "settled") and state["pending_capture_batches"] == 0,
                "capture has not drained")
        self.check()
        groups, _, self.sources = Candidates(state, None)
        self.recipes = defaultdict(list)
        for group in groups.values():
            for row in group:
                self.recipes[row[2]["case"]["recipe"]].append(row)
        self.fields = Load(self.guard / "FieldCycle.json")
        self.epoch = digest(dict(pins=self.fields["pins"], sources=self.sources))
        self.base = Path(self.fields["output"]) / self.epoch
        self.token = digest(dict(pins=self.config["pins"], epoch=self.epoch))
        self.folder = self.output / self.token
        self.folder.mkdir(exist_ok=True)
        Require(self.fields["pins"]["reader"] == self.config["pins"]["reader"], "reader pin mismatch")

    def check(self):
        if ((self.guard / "Stop.json").exists() or Load(self.path) != self.config
                or ReadBytes(self.guard / "Status.json") != self.raw):
            raise RuntimeError("guard admission changed")
        Clean(ROOT, self.config["pins"]["runner"])
        Clean(self.reader, self.config["pins"]["reader"])

    def sdk(self):
        sys.path.insert(0, str(self.reader / "src"))
        import convert
        Require(Path(convert.__file__).resolve().is_relative_to(self.reader / "src"), "unexpected reader")

    def rule(self, recipe):
        live = Load(self.base / "Active.json")
        rule = live[recipe]
        record = Load(self.base / (recipe + ".json"))
        Require(rule["pins"] == self.fields["pins"] and rule == record["plan"]
                and rule["recipe"] == recipe and len(record["cases"]) >= 3, "missing independent rule")
        return rule
