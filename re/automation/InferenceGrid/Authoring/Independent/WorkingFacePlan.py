# SPDX-License-Identifier: MIT
"""Reserve independent P04 face witnesses alongside the current cut experiments."""
from pathlib import Path
import sqlite3
import subprocess


def Select(spec,revision,snapshot,registry_tokens,exclusions,existing,pending):
    try:
        from CutControlAliases import Tokens
        from HoleFaceOccurrenceOwner import Discover
        from HoleFaceOccurrenceChallenge import Prepare,Replay,CheckExposure
        from OperationFields import Require
        profile=spec.get("face_occurrence_owner")
        if profile is not None:
            Require(isinstance(profile,dict),"invalid face owner")
            store=Path(spec["store"]).absolute()/"Exposure.sqlite3"
            Require(Path(profile.get("store_path",store)).absolute()==store,"face exposure store differs")
            profile=dict(profile,store_path=str(store))
        scope=(revision,spec["baseline"],snapshot,spec["build"],spec["working_reader"])
        prior=Discover(profile,*scope)
        if prior["status"]=="held":
            return prior
        competing=set()
        for case in pending:
            competing.update(Tokens(case))
        if prior["status"]=="resumed":
            plan=prior["plan"]
            Replay(plan,prior["sha256"])
            CheckExposure(plan,registry_tokens)
            Require(all(competing.isdisjoint(row["tokens"]) for row in plan["cases"]),
                    "reserved face controls overlap proposed cut experiments")
            selected=dict(plan=plan,sha256=prior["sha256"])
        else:
            Require(prior["status"]=="absent","unexpected face calibration state")
            for case in existing:
                if case["recipe"]=="P04":
                    competing.update(Tokens(case))
            selected=Prepare(registry_tokens,competing,*scope)
            Require(all(set(exclusions).isdisjoint(row["tokens"]) for row in selected["plan"]["cases"]),
                    "face controls overlap existing experiments")
        return dict(status="prepared",capture_authorized=False,**selected)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError) as exc:
        return dict(status="held",reason=str(exc)[:280],capture_authorized=False)
