import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from Investigator.RepairIntake import import_charges
from Investigator.RepairStaging import stage_candidate
from Investigator.Source import Sources
from Investigator.Storage import digest, git, read, record, reserve


def child(mode, work, intake, proposal, name):
    if mode == "import":
        authorization = {"mode": "limited", "total_calls": len(intake["reservations"]) + 2,
                         "basis": "independent process admission fixture", "approved_at": "2026-12-09T00:00:00+00:00"}
        import_charges(work / "Ledger", intake, authorization, lambda: False)
        reserve(work / "Ledger", work / "Ledger" / name, authorization, lambda: False)
    else:
        sources = Sources(ROOT, work / name, git(ROOT, "rev-parse", "HEAD"))
        result = stage_candidate(proposal, read(proposal / "Proposal.json"), read(proposal / "OriginalSources.json"), sources)
        record(work / (name + ".json"), result)


def exercise(work, intake_path, proposal):
    work.mkdir(parents=True)
    intake = read(intake_path)
    for mode in ("import", "stage"):
        processes = [subprocess.Popen([sys.executable, "-B", __file__, mode, str(work), str(intake_path), str(proposal), name],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE) for name in ("Alpha", "Bravo")]
        for process in processes:
            stdout, stderr = process.communicate(timeout=120)
            if process.returncode:
                raise RuntimeError((stdout + stderr).decode(errors="replace")[-2000:])
    imported = list((work / "Ledger/ImportedGapRequests").glob("*/Request.json"))
    expected = {entry["request_sha256"] for entry in intake["reservations"]}
    if {digest(path.read_bytes()) for path in imported} != expected or len(imported) != len(expected):
        raise RuntimeError("concurrent admission changed or duplicated prior charges")
    charges = [read(work / "Ledger" / name / "Request.json")["charge"] for name in ("Alpha", "Bravo")]
    if sorted(charges) != [len(expected) + 1, len(expected) + 2]:
        raise RuntimeError("concurrent reservations undercounted admitted prior charges")
    stages = [read(work / (name + ".json")) for name in ("Alpha", "Bravo")]
    if stages[0]["stage_owner"] == stages[1]["stage_owner"]:
        raise RuntimeError("distinct worktrees shared a staging owner")
    for stage in stages:
        path = proposal / "StageOwners" / stage["stage_owner"] / "Staged.json"
        if digest(path.read_bytes()) != stage["staged_sha256"]:
            raise RuntimeError("another worktree overwrote staging proof")
    record(work / "Proof.json", {"concurrent_import": True, "exact_prior_charges": True,
                                "distinct_stage_owners": True, "shared_proposal": True})


if __name__ == "__main__":
    if len(sys.argv) == 4:
        exercise(*map(Path, sys.argv[1:]))
    else:
        child(sys.argv[1], Path(sys.argv[2]), read(Path(sys.argv[3])), Path(sys.argv[4]), sys.argv[5])
