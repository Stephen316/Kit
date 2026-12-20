import argparse
import json
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import RepairReader
from RepairTickets import Identity, Publish, Read
from RepairVerification import (API_DOCS, COAUTHOR, INSERT_RECIPES, OWNER, REQUIRED_DOCUMENTS, ROOT, WORKTREES,
                                Compare, Compile, CoverageAdded, CoverageAllowed, CoverageChecks,
                                CoverageRecipes, Git, Lock, Log, ReaderAllowed, Replay, Sha, Snapshot,
                                ValidateDiff, Worktree)


def Fetch(args, repo, branch):
    ref = "refs/kit/repair/" + Identity([str(args.output), args.remote, branch])
    Git(repo, "fetch", "--no-tags", "--no-write-fetch-head", args.remote, "refs/heads/" + branch + ":" + ref)
    return Sha(Git(repo, "rev-parse", ref).stdout.strip())


def Integrated(tree, owner, commit):
    if Git(tree, "merge-base", "--is-ancestor", commit, owner, check=False).returncode == 0:
        return commit
    return Git(tree, "log", "-1", "--format=%H", "--fixed-strings",
               "--grep=(cherry picked from commit " + commit + ")", owner).stdout.strip()


def Ready(path, owner, repairs, reader):
    recipes = sorted({recipe for row in repairs.values() for recipe in row["recipes"]})
    Publish(path, dict(sha=owner, recipes=recipes, repairs=repairs, **reader))


def IntegrateReader(args, owner, row):
    repo, pinned = RepairReader.ReaderPin(args)
    commit, base = Sha(row["reader_sha"]), Sha(row["base"])
    if row["commit"] != commit or Git(repo, "rev-parse", commit + "^").stdout.strip() != base:
        raise ValueError("accepted reader repair parent differs from its reader pin")
    Git(args.repo, "merge-base", "--is-ancestor", Sha(row["owner_commit"]), owner)
    ValidateDiff(repo, base, commit, allowed=ReaderAllowed)
    branch = RepairReader.READER_BRANCH
    remote = Fetch(args, repo, branch)
    if pinned not in (base, commit) or remote not in (base, commit):
        raise ValueError("reader branch or configured pin advanced beyond the verified repair")
    pin = args.reader_pins / commit
    pin.parent.mkdir(parents=True, exist_ok=True)
    if not pin.exists():
        Git(repo, "worktree", "add", "--quiet", "--detach", str(pin), commit)
    if pin.resolve() != pin or Git(pin, "rev-parse", "--show-toplevel").stdout.strip().lower() != pin.as_posix().lower():
        raise ValueError("reader pin path is redirected or is not a worktree root")
    if Git(pin, "rev-parse", "HEAD").stdout.strip() != commit or Git(
        pin, "--no-optional-locks", "status", "--porcelain"
    ).stdout:
        raise ValueError("reader pin worktree differs from the accepted repair")
    if remote != commit:
        Git(repo, "push", "--no-verify", args.remote, commit + ":refs/heads/" + branch)
    return dict(reader_sha=commit, reader=str(pin))


def ApplyCoverage(tree, owner, base, commit, row):
    ValidateDiff(tree, base, commit, allowed=CoverageAllowed)
    before = json.loads(Git(tree, "show", f"{base}:{INSERT_RECIPES}").stdout)
    after = json.loads(Git(tree, "show", f"{commit}:{INSERT_RECIPES}").stdout)
    added = CoverageAdded(before, after, row["features"])
    if {item["id"] for item in added} != row["recipes"].keys():
        raise ValueError("coverage commit differs from accepted recipes")
    result = Git(tree, "cherry-pick", "--no-commit", commit, check=False)
    if result.returncode:
        conflicts = Git(tree, "diff", "--name-only", "--diff-filter=U", "-z").stdout.rstrip("\0").split("\0")
        if conflicts != [INSERT_RECIPES]:
            raise ValueError("coverage cherry-pick failed: " + result.stdout + result.stderr)
        current = json.loads(Git(tree, "show", f"{owner}:{INSERT_RECIPES}").stdout)
        current["recipes"].extend(added)
        (tree / INSERT_RECIPES).write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")
        Git(tree, "add", "--", INSERT_RECIPES)
    recipes = CoverageRecipes(tree, owner, row["features"])
    if set(recipes) != row["recipes"].keys():
        raise ValueError("integrated coverage differs from accepted recipes")
    Git(tree, "diff", "--cached", "--check", owner)
    return recipes


def IntegrateOwner(args, path, owner, pending, ready, reader):
    repairs = path.parent
    paths = ()
    if (all(row.get("kind") != "coverage" for row in pending.values())
            and Git(args.repo, "config", "--local", "--bool", "--get", "extensions.worktreeConfig",
                    check=False).stdout.strip() == "true"):
        paths = ("re/automation", "src", *REQUIRED_DOCUMENTS)
    with Worktree(args.repo, args.worktrees, "integrate", owner, paths) as tree, TemporaryDirectory(prefix="kit-integrate-") as work:
        scratch = Path(work)
        snapshot = scratch / "Measurements.jsonl"
        count = Snapshot(args.output, snapshot)
        baseline = Replay(tree, snapshot, scratch / "Baseline.jsonl")
        for identity, row in pending.items():
            try:
                commit, base = Sha(row["commit"]), Sha(row["base"])
                if done := Integrated(tree, owner, commit):
                    if identity not in ready:
                        ready[identity] = {**row, "commit": done, "repair_commit": commit}
                    continue
                if Git(tree, "rev-parse", commit + "^").stdout.strip() != base:
                    raise ValueError("accepted repair parent differs from its pinned owner")
                if row.get("kind") == "coverage":
                    recipes = ApplyCoverage(tree, owner, base, commit, row)
                    CoverageChecks(tree, scratch, args, recipes)
                else:
                    ValidateDiff(tree, base, commit)
                    Git(tree, "cherry-pick", "--no-commit", commit)
                    if Git(tree, "diff", "--cached", "--quiet", check=False).returncode == 0:
                        Git(tree, "cherry-pick", "--abort", check=False)
                        Git(tree, "reset", "--hard", owner)
                        ready[identity] = {**row, "commit": owner, "repair_commit": commit}
                        Ready(path, owner, ready, reader)
                        Log(repairs, f"{identity} already present in {owner}")
                        continue
                    Compile(tree, scratch, args.interop)
                replay = Replay(tree, snapshot, scratch / "Candidate.jsonl")
                Compare(baseline, replay, row["recipes"], count, coverage=row.get("kind") == "coverage")
                message = Git(tree, "show", "-s", "--format=%B", commit).stdout.strip()
                if message.endswith(COAUTHOR):
                    message = message[:-len(COAUTHOR)].rstrip()
                Git(tree, "commit", "-m", message, "-m", f"(cherry picked from commit {commit})", "-m", COAUTHOR)
                revision = Sha(Git(tree, "rev-parse", "HEAD").stdout.strip())
                Git(tree, "push", "--no-verify", args.remote, revision + ":refs/heads/" + OWNER)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
                unresolved = Git(tree, "diff", "--name-only", "--diff-filter=U", "-z").stdout
                if unresolved:
                    Publish(repairs / "Conflicts" / (Identity([identity, owner, row]) + ".json"),
                            dict(ticket=identity, owner=owner, candidate=row, paths=unresolved.rstrip("\0").split("\0")))
                Git(tree, "cherry-pick", "--abort", check=False)
                Git(tree, "reset", "--hard", owner)
                Log(repairs, f"{identity} integration deferred: {error} {getattr(error, 'stderr', '') or ''}")
                continue
            owner, baseline = revision, replay
            ready[identity] = {**row, "commit": owner, "repair_commit": commit}
            Ready(path, owner, ready, reader)
            Log(repairs, f"{identity} integrated {owner} replayed={count}")
        if ready:
            Ready(path, owner, ready, reader)
    return owner


def Integrate(args):
    repairs = args.output / "Repairs"
    with Lock(repairs / "Integrate.lock"):
        accepted = Read(repairs / "Accepted.json", {})
        path = repairs / "Ready.json"
        existing = Read(path, {})
        ready = existing.get("repairs", {})
        pending = {key: row for key, row in accepted.items() if key not in ready}
        if not pending:
            return
        reader = {key: existing[key] for key in ("reader_sha", "reader") if key in existing}
        owner = Fetch(args, args.repo, OWNER)
        owner_pending = {key: row for key, row in pending.items() if not row.get("reader_sha")}
        owner_pending = {key: row for key, row in owner_pending.items()
                         if not (repairs / "Conflicts" / (Identity([key, owner, row]) + ".json")).exists()}
        if owner_pending:
            owner = IntegrateOwner(args, path, owner, owner_pending, ready, reader)
        for identity, row in pending.items():
            if not row.get("reader_sha"):
                continue
            try:
                reader = IntegrateReader(args, owner, row)
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                Log(repairs, f"{identity} reader integration deferred: {error} {getattr(error, 'stderr', '') or ''}")
                continue
            ready[identity] = {**row, **reader}
            Ready(path, owner, ready, reader)
            Log(repairs, f"{identity} integrated reader {reader['reader_sha']} replayed={row['measurements']}")


def Main():
    parser = argparse.ArgumentParser(description="Publish accepted registry owner and reader repairs")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--worktrees", type=Path, default=WORKTREES)
    parser.add_argument("--registry-config", type=Path)
    parser.add_argument("--reader-pins", type=Path, default=Path("D:/KitRuns/ReaderPins"))
    parser.add_argument("--interop", type=Path)
    parser.add_argument("--api-docs", type=Path, default=API_DOCS)
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--poll-seconds", type=float)
    args = parser.parse_args()
    args.output = args.output.resolve(strict=True)
    args.repo = args.repo.resolve(strict=True)
    args.worktrees = args.worktrees.resolve()
    args.api_docs = args.api_docs.resolve()
    if args.interop:
        args.interop = args.interop.resolve()
    args.reader_pins = args.reader_pins.resolve()
    if args.poll_seconds is None:
        Integrate(args)
        return
    if args.poll_seconds <= 0:
        parser.error("poll interval must be positive")
    while True:
        if (args.output / "PauseRepairs.json").exists():
            time.sleep(args.poll_seconds)
            continue
        try:
            Integrate(args)
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            Log(args.output / "Repairs", f"integration pass failed: {error} {getattr(error, 'stderr', '') or ''}")
        time.sleep(args.poll_seconds)


if __name__ == "__main__":
    Main()
