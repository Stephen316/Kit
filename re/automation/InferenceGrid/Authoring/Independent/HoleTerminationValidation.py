# SPDX-License-Identifier: MIT
"""Independently validate frozen blind/through termination controls."""
import sqlite3
from contextlib import closing
from pathlib import Path

from HoleTerminationTransfer import Learn,FreezeCandidate,ReplayValidation,Observe,Check
from HoleSupportLearning import Context,Exposure,Receipt
from OperationFields import Require,ReadBytes
from Records import digest
from VerifyRules import CheckFrozen

ROLES=("validation_a","validation_b")

def Validate(plan,pin,training,receipts,host,capture_root,claims,store_path):
    controls={row["role"]:row for row in ReplayValidation(plan,pin,training)["cases"]}
    Require(set(receipts)==set(ROLES),"termination validation receipt roster differs")
    replay=Learn(store_path,plan["baseline"],plan["build"],training["forbidden_tokens"])
    Require(replay==training and digest(training)==plan["training_sha256"],"termination training evidence changed")
    frozen=FreezeCandidate(training);Require(frozen["sha256"]==plan["program_sha256"],"termination candidate changed")
    store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();record,guard,snapshot=Context(db,plan,capture_root)
        forbidden=Exposure(db)|set(training["excluded_tokens"]);actual=set();cases=[]
        for role in ROLES:
            row=controls[role];Require(forbidden.isdisjoint(row["tokens"]),"termination validation case exposed")
            case=Receipt(plan,pin,role,row,receipts[role],host,claims,discriminator="hole-termination")
            Require((forbidden|actual).isdisjoint(case["tokens"]),"termination actual evidence overlaps exposure")
            actual.update(case["tokens"]);cases.append(Observe(case,plan["build"]))
        Check(frozen["program"]["model"],cases)
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"termination evidence changed")
    return dict(status="qualified_candidate",plan_sha256=pin,program_sha256=frozen["sha256"],model=frozen["program"]["model"],
                validation=cases,validation_tokens=sorted(actual),validation_receipts=receipts,
                publication=False,native_acceptance="not_established")
