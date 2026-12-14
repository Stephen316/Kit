import os
import shlex
import signal
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src"), str(ROOT)]
from Investigator import Source
from Investigator.Source import Sources
from Investigator.Storage import digest, git, read, record
from Processes import process_start


SOURCE = "src/convert/adapters/solidworks/ReadFixture.py"
DOC = "Documentation/Fixture.md"


def smudge(work):
    data = sys.stdin.buffer.read()
    operator = os.environ.get("KIT_OPERATOR_SPARSE_GATE")
    release = work / ("OperatorRelease" if operator else "Release")
    if not release.exists():
        marker = "OperatorSmudge.json" if operator else (
            "SparseSmudge.json" if os.environ.get("KIT_FIXTURE_SPARSE_GATE") else "Smudge.json")
        record(work / marker, {"pid": os.getpid()})
        until = time.monotonic() + 120
        while not release.exists() and time.monotonic() < until:
            time.sleep(0.1)
    sys.stdout.buffer.write(data)


def worker(work, session):
    packet = read(session / "job.json")
    os.environ["GIT_INDEX_FILE"] = str(work / "ExternalIndex")
    if packet["attempt"] == 1:
        original_git = Source.git

        def branch_gap(root, *args, **kwargs):
            if args[:4] == ("worktree", "add", "--no-checkout", "-b"):
                original_git(root, "branch", args[4], args[6])
                record(work / "BranchGap.json", {"branch": args[4]})
                time.sleep(120)
            return original_git(root, *args, **kwargs)

        Source.git = branch_gap
    elif packet["attempt"] == 2:
        original_git = Source.git

        def sparse_gap(root, *args, **kwargs):
            if args[:2] == ("sparse-checkout", "set"):
                original_git(root, "sparse-checkout", "set", "--no-cone", "/Documentation/", **kwargs)
                original_git(root, "checkout-index", "--all", "--quiet", **kwargs)
                kwargs["env"] = dict(kwargs["env"], KIT_FIXTURE_SPARSE_GATE="1")
            return original_git(root, *args, **kwargs)

        Source.git = sparse_gap
    elif packet["attempt"] == 3:
        original_read = Source.read

        def lock_gap(path, *args, **kwargs):
            if path.name == "SourcePreparation.json":
                ticket_path = path.with_name("SourcePreparationSparseLocks") / "Active.json"
                if ticket_path.exists():
                    ticket = original_read(ticket_path)
                    marker = Path(ticket["binding"]["target"] + ".lock")
                    if ticket["pid"] == os.getpid() and marker.exists():
                        record(work / "SparseHeld.json", {"lock": str(marker), "ticket": ticket})
                        time.sleep(120)
            return original_read(path, *args, **kwargs)

        Source.read = lock_gap
    sources = Sources(work / "Origin", work / "Proposal", read(work / "Fixture.json")["revision"])
    assert sources.read(SOURCE)["text"] == "value = 7"
    assert sources.read(DOC)["text"] == "fixture documentation"
    record(work / "Materialized.json", {"attempt": packet["attempt"]})
    record(session / "result.json", {"outcome": "completed", "reason": "owned source checkout materialized",
                                    "records": {"count": 2, "inputs": [], "tokenless": True}})


def interrupt(host, work, marker, check, idle):
    child = host.StartRun("--idle-seconds", str(idle), "--max-seconds", "105")
    try:
        owned = host.WaitSession("same-source", Timeout=45)
        until = time.monotonic() + 40
        while not (work / marker).exists():
            if child.poll() is not None or time.monotonic() > until:
                raise RuntimeError(f"source process did not reach {marker}")
            time.sleep(0.1)
        before = check()
        assert process_start(owned["pid"], live=True) == owned["process_start"]
        os.kill(owned["pid"], signal.SIGTERM)
        return before, child
    except BaseException:
        (work / "Release").touch()
        child.communicate(timeout=115)
        raise


def operator_sparse_edit(work, peer):
    target = Path(git(peer.workspace, "rev-parse", "--path-format=absolute", "--git-path", "info/sparse-checkout"))
    git(peer.workspace, "update-index", "--refresh")
    git(peer.workspace, "sparse-checkout", "set", "--no-cone", "/Documentation/")
    original = target.read_bytes()
    prepared = work / "PreparedSparse"
    prepared.write_bytes(b"/Documentation/\n/AGENTS.md\n")
    journal = work / "OperatorFixtureJournal.json"
    expected = {"inherited_sparse_sha256": digest(original)}
    record(journal, expected)

    def refuses(message):
        try:
            peer.install_sparse(prepared, target, journal, expected)
        except ValueError as error:
            assert message in str(error), error
        else:
            raise RuntimeError("investigator replaced operator sparse metadata")

    with ThreadPoolExecutor(max_workers=1) as pool:
        edit = pool.submit(git, peer.workspace, "sparse-checkout", "set", "--no-cone", "/src/",
                           env=dict(os.environ, KIT_OPERATOR_SPARSE_GATE="1"))
        try:
            until = time.monotonic() + 15
            while not (work / "OperatorSmudge.json").exists():
                if edit.done() or time.monotonic() >= until:
                    raise RuntimeError("operator Git did not hold a real sparse-checkout lock")
                time.sleep(0.1)
            held = target.with_name(target.name + ".lock")
            before = held.stat()
            refuses("existing Git lock")
            assert os.path.samestat(held.stat(), before) and target.read_bytes() == original
        finally:
            (work / "OperatorRelease").touch()
        edit.result()
    operator_result = target.read_bytes()
    assert operator_result == b"/src/\n"
    refuses("differs from its inherited pin")
    assert target.read_bytes() == operator_result
    git(peer.workspace, "sparse-checkout", "set", "--no-cone", "/Documentation/")
    peer.install_sparse(prepared, target, journal, expected)
    mtime = target.stat().st_mtime_ns
    peer.install_sparse(prepared, target, journal, expected)
    assert target.read_bytes() == prepared.read_bytes() and target.stat().st_mtime_ns == mtime


def exercise(work):
    from tests.Research.SupervisorClient import FixtureJob, SessionHost

    origin = work / "Origin"
    origin.mkdir(parents=True)
    git(origin, "init")
    for path, content in ((SOURCE, "value = 7\n"), (DOC, "fixture documentation\n"),
                          ("pyproject.toml", "[project]\nname = \"fixture\"\n"),
                          ("uv.lock", "version = 1\n"),
                          (".gitattributes", SOURCE + " filter=kit-delayed\n")):
        target = origin / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    git(origin, "add", ".")
    git(origin, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "Fixture")
    revision = git(origin, "rev-parse", "HEAD")
    git(origin, "sparse-checkout", "set", "--no-cone", "/Documentation/")
    origin_patterns = Path(git(origin, "rev-parse", "--path-format=absolute", "--git-path", "info/sparse-checkout"))
    prior_patterns = origin_patterns.read_bytes()
    record(work / "Fixture.json", {"revision": revision})
    (work / "ExternalIndex").write_bytes(b"untouchable external index sentinel")
    git(origin, "config", "filter.kit-delayed.smudge", shlex.join([
        Path(sys.executable).as_posix(), ROOT.joinpath("re/automation/Investigator/SourcePreparationSmoke.py").as_posix(),
        "--smudge", work.as_posix()]))
    git(origin, "config", "filter.kit-delayed.clean", "cat")
    git(origin, "config", "filter.kit-delayed.required", "true")
    host = SessionHost(work, {"source": 1}, {"fixture.source": "source"})
    registry = read(work / "Runners.json")
    registry["runners"]["fixture.source"]["argv"] = [
        sys.executable, str(Path(__file__)), "--worker", str(work), "{session}"]
    record(work / "Runners.json", registry)
    host.SubmitJobs([FixtureJob("same-source", "fixture.source", lease_seconds=20, max_attempts=5,
                                retry_base_seconds=2)])
    proposal = work / "Proposal"

    def check_branch_gap():
        pinned = read(proposal / "SourcePreparation.json")
        branch = read(work / "BranchGap.json")["branch"]
        assert pinned["state"] == "worktree_pending" and pinned["branch"] == branch
        assert git(origin, "rev-parse", "refs/heads/" + branch) == revision
        assert not (proposal / "Worktree").exists()

    _, first = interrupt(host, work, "BranchGap.json", check_branch_gap, 1)
    output, error = first.communicate(timeout=115)
    assert first.returncode == 0, error
    recovered = host.ReadJob("same-source")
    assert (recovered["state"], recovered["attempts"]) == ("queued", 1), (recovered, output)
    def check_sparse_gap():
        preparation = read(proposal / "SourcePreparation.json")
        assert preparation["state"] == "install_pending" and preparation["inherited_sparse_sha256"] is not None
        assert {path.name for path in (proposal / "Worktree").iterdir()} == {".git"}
        scratch_doc, = proposal.glob("SourceIndex-*/SparseWorktree/" + DOC)
        return scratch_doc, scratch_doc.read_bytes(), scratch_doc.stat().st_mtime_ns

    sparse_doc, second = interrupt(host, work, "SparseSmudge.json", check_sparse_gap, 3)
    output, error = second.communicate(timeout=115)
    assert second.returncode == 0, error
    recovered = host.ReadJob("same-source")
    assert (recovered["state"], recovered["attempts"]) == ("queued", 2), (recovered, output)

    def check_owned_lock():
        held = read(work / "SparseHeld.json")
        marker, ticket = Path(held["lock"]), held["ticket"]
        assert marker.stat().st_ino == ticket["inode"] and digest(marker.read_bytes()) == ticket["bytes_sha256"]
        assert read(proposal / "SourcePreparation.json")["state"] == "install_pending"
        return marker, ticket

    (abandoned_lock, abandoned_ticket), third = interrupt(host, work, "SparseHeld.json", check_owned_lock, 6)
    output, error = third.communicate(timeout=115)
    assert third.returncode == 0, error
    recovered = host.ReadJob("same-source")
    assert (recovered["state"], recovered["attempts"]) == ("queued", 3), (recovered, output)
    assert abandoned_lock.exists()
    child = host.StartRun("--idle-seconds", "12", "--max-seconds", "105")
    try:
        owned = host.WaitSession("same-source", Timeout=45)
        until = time.monotonic() + 40
        while not (work / "Smudge.json").exists():
            if child.poll() is not None or time.monotonic() > until:
                raise RuntimeError("actual Git smudge filter did not start")
            time.sleep(0.1)
        assert read(proposal / "SourcePreparation.json")["state"] == "sparse_ready"
        assert not (proposal / "Checkout.json").exists()
        materialized_doc = proposal / "Worktree" / DOC
        prior_doc = materialized_doc.read_bytes()
        prior_mtime = materialized_doc.stat().st_mtime_ns
        filter_pid = read(work / "Smudge.json")["pid"]
        filter_start = process_start(filter_pid, live=True)
        assert filter_start is not None
        assert process_start(owned["pid"], live=True) == owned["process_start"]
        os.kill(owned["pid"], signal.SIGTERM)
        output, error = child.communicate(timeout=110)
        if child.returncode:
            raise RuntimeError(error)
    finally:
        if child.poll() is None:
            (work / "Release").touch()
            child.communicate(timeout=115)
    interrupted = host.ReadJob("same-source")
    assert (interrupted["state"], interrupted["attempts"]) == ("queued", 4), (interrupted, output)
    assert not (proposal / "Checkout.json").exists()
    assert process_start(filter_pid, live=True) != filter_start
    (work / "Release").touch()
    events = host.RunIdle(IdleSeconds=20, MaxSeconds=75)
    job = host.ReadJob("same-source")
    assert (job["state"], job["attempts"]) == ("completed", 5), (job, events)
    assert read(work / "Materialized.json")["attempt"] == 5
    archive_record = read(proposal / "SourcePreparationSparseLocks" / (abandoned_ticket["nonce"] + ".Abandoned.json"))
    assert archive_record["ticket"] == abandoned_ticket and not abandoned_lock.exists()
    archive = Path(archive_record["archive"])
    assert archive.stat().st_ino == abandoned_ticket["inode"]
    assert digest(archive.read_bytes()) == abandoned_ticket["bytes_sha256"]
    assert read(proposal / "Checkout.json")["revision"] == revision
    assert materialized_doc.read_bytes() == prior_doc and materialized_doc.stat().st_mtime_ns == prior_mtime
    assert sparse_doc[0].read_bytes() == sparse_doc[1] and sparse_doc[0].stat().st_mtime_ns == sparse_doc[2]
    assert not list(work.rglob("Request.json"))
    assert (work / "ExternalIndex").read_bytes() == b"untouchable external index sentinel"
    assert origin_patterns.read_bytes() == prior_patterns
    with ThreadPoolExecutor(max_workers=2) as pool:
        preparations = [pool.submit(Sources, origin, work / folder, revision) for folder in ("PeerOne", "PeerTwo")]
        peers = [future.result() for future in preparations]
    assert len({peer.branch for peer in peers}) == 2
    assert all(peer.read(SOURCE)["text"] == "value = 7" for peer in peers)
    operator_sparse_edit(work, peers[0])
    record(work / "Proof.json", {"status": "passed", "real_git": True, "real_supervisor": True,
                                 "branch_gap_recovered": True, "sparse_setup_interrupted": True,
                                 "checkout_interrupted": True, "completed_attempt": 5,
                                 "parallel_preparations": 2, "external_index_unchanged": True,
                                 "inherited_sparse_origin_unchanged": True, "operator_sparse_edit_preserved": True,
                                 "dead_owned_sparse_lock_recovered": True,
                                 "model_requests": 0})


if __name__ == "__main__":
    if sys.argv[1] == "--smudge":
        smudge(Path(sys.argv[2]))
    elif sys.argv[1] == "--worker":
        worker(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        exercise(Path(sys.argv[1]).resolve())
