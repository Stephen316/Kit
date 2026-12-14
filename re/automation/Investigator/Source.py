import ast
import json
import os
import stat
import re
import shutil
import tempfile
import secrets
from pathlib import Path, PurePosixPath
from time import monotonic, sleep

from Corpus import git_environment
from Investigator.Privacy import public_source, public_text
from Investigator.Storage import Busy, digest, git as run_git, lock, read, record
from Processes import process_start
from RuntimeMetadata import REQUIRED_METADATA, require_metadata


READ_ROOTS = ("src/convert/", "re/automation/", "re/solidworks/", "re/Playbook/", "Documentation/",
              ".agents/skills/standard-pr-practice/", "AGENTS.md")
WRITE_ROOTS = ("src/convert/adapters/solidworks/", "re/automation/CaptureTools/", "re/automation/InferenceGrid/",
               "re/solidworks/", "Documentation/Changes/", "Documentation/Gotchas/")
DENIED_PARTS = {"PairedCaptures", "Acceptance", "examples", "data", "corpus", "NativeAttempts"}
SPARSE_PATTERNS = (
    "/src/", "/Cli/", "/Documentation/", "/re/automation/", "/re/Playbook/", "/.agents/", "/AGENTS.md",
    "/re/solidworks/**/*.md", "/re/solidworks/**/*.py",
    "!/re/automation/Acceptance/", "!/re/automation/NativeAttempts/",
    *("/" + name for name in REQUIRED_METADATA),
)


def git(root, *args, timeout=120, env=None):
    return run_git(root, "--no-replace-objects", *args, timeout=timeout,
                   env=git_environment() if env is None else env)


def safe_path(root, target):
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("source escaped the isolated worktree")
    current = target
    while current != root:
        if os.path.lexists(current):
            attributes = current.lstat()
            if stat.S_ISLNK(attributes.st_mode) or getattr(attributes, "st_file_attributes", 0) & 0x400:
                raise ValueError("source ancestors must not be links or reparse points")
        current = current.parent
    return target


def _matches_sparse_lock(path, ticket):
    identity = path.lstat()
    return (stat.S_ISREG(identity.st_mode) and not getattr(identity, "st_file_attributes", 0) & 0x400
            and (identity.st_dev, identity.st_ino) == (ticket.get("device"), ticket.get("inode"))
            and identity.st_size <= 64 * 1024 and digest(path.read_bytes()) == ticket.get("bytes_sha256"))


def _sparse_owner_exited(pid, started):
    observed = process_start(pid, live=True)
    if observed is not None or os.name == "nt":
        return observed != started
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        return False
    return False


class Sources:
    def __init__(self, root, directory, revision):
        self.root, self.directory, self.revision = root, directory, revision
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.workspace = directory / "Worktree"
        self.branch = "codex/research-agent-" + digest(str(directory))[:16]
        descriptor = lock(directory / "SourcePreparation.lock")
        try:
            self.materialize()
        finally:
            os.close(descriptor)

        self.paths = set(git(root, "ls-tree", "-r", "--name-only", revision).splitlines())
        self.edits = {}
        for path in directory.glob("SourceEdits/*.json"):
            value = json.loads(path.read_bytes())
            self.edits[value["path"]] = value["sha256"]
        self.paths.update(self.edits)

    def check_identity(self, common):
        safe_path(self.directory, self.workspace)
        if Path(git(self.workspace, "rev-parse", "--show-toplevel")).resolve() != self.workspace.resolve():
            raise ValueError("proposal path is not a linked source worktree")
        if git(self.workspace, "rev-parse", "HEAD") != self.revision:
            raise ValueError("investigation worktree differs from its pinned base")
        if git(self.workspace, "branch", "--show-current") != self.branch:
            raise ValueError("proposal worktree no longer owns its expected task branch")
        if Path(git(self.workspace, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve() != common:
            raise ValueError("proposal worktree belongs to another repository")

    def materialize(self):
        checkout = self.directory / "Checkout.json"
        preparation = self.directory / "SourcePreparation.json"
        common = Path(git(self.root, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
        ref = "refs/heads/" + self.branch
        identity = {"schema": 1, "revision": self.revision, "branch": self.branch,
                    "common_git_dir": str(common), "workspace": str(self.workspace.resolve())}
        if checkout.exists():
            saved = read(checkout)
            if (saved.get("branch"), saved.get("revision"), saved.get("status")) != (
                    self.branch, self.revision, "materialized"):
                raise ValueError("proposal checkout receipt differs from its pinned source")
            self.check_identity(common)
            self.check_materialized()
            return
        if any(self.directory.glob("SourceEdits/*.json")):
            raise ValueError("unfinished source preparation has recorded proposal edits")
        if preparation.exists():
            saved = read(preparation)
            state = saved.get("state")
            custody = {}
            if state == "install_pending":
                previous = saved.get("inherited_sparse_sha256")
                if previous is not None and (not isinstance(previous, str) or not re.fullmatch(r"[a-f0-9]{64}", previous)):
                    raise ValueError("invalid inherited source sparsity pin")
                custody["inherited_sparse_sha256"] = previous
            if state not in {"worktree_pending", "install_pending", "sparse_ready"} or saved != dict(
                    identity, state=state, **custody):
                raise ValueError("unfinished source preparation differs from its ownership journal")
        else:
            if (os.path.lexists(self.workspace)
                    or git(self.root, "for-each-ref", "--format=%(refname)", ref)):
                raise ValueError("unfinished source worktree or branch has no ownership journal")
            state = "worktree_pending"
            record(preparation, dict(identity, state=state))
        if not os.path.lexists(self.workspace):
            if state != "worktree_pending":
                raise ValueError("prepared source worktree is missing")
            self.attach_worktree(common, ref)
        self.check_identity(common)
        linked = Path(git(self.workspace, "rev-parse", "--absolute-git-dir"))
        if linked.parent != common / "worktrees":
            raise ValueError("proposal does not own a linked Git directory")
        safe_path(common, linked)
        index = Path(git(self.workspace, "rev-parse", "--path-format=absolute", "--git-path", "index"))
        if index != linked / "index":
            raise ValueError("proposal index is outside its linked Git directory")
        safe_path(linked, index)
        with tempfile.TemporaryDirectory(prefix="SourceIndex-", dir=self.directory) as temporary:
            attempt = Path(temporary) / "index"
            environment = dict(git_environment(), GIT_INDEX_FILE=str(attempt.resolve()))
            if state in {"worktree_pending", "install_pending"}:
                if any(path.name != ".git" for path in self.workspace.iterdir()):
                    raise ValueError("source worktree contains unexpected files before sparse preparation")
                sparse_file = safe_path(linked, linked / "info" / "sparse-checkout")
                if state == "worktree_pending":
                    inherited = sparse_file.read_bytes() if sparse_file.exists() else None
                    if inherited is not None:
                        origin_sparse = Path(git(self.root, "rev-parse", "--path-format=absolute",
                                                 "--git-path", "info/sparse-checkout"))
                        if not origin_sparse.is_file() or origin_sparse.read_bytes() != inherited:
                            raise ValueError("linked source sparsity differs from its originating worktree")
                    custody = {"inherited_sparse_sha256": digest(inherited) if inherited is not None else None}
                    record(preparation, dict(identity, state="install_pending", **custody))
                install_record = dict(identity, state="install_pending", **custody)
                sparse_tree = Path(temporary) / "SparseWorktree"
                sparse_tree.mkdir()
                sparse_git = Path(temporary) / "SparseGit"
                sparse_git.mkdir()
                (sparse_git / "HEAD").write_text(self.revision + "\n", encoding="ascii")
                sparse_environment = dict(environment, GIT_DIR=str(sparse_git), GIT_COMMON_DIR=str(common),
                                          GIT_WORK_TREE=str(sparse_tree.resolve()))
                git(self.workspace, "read-tree", self.revision, timeout=600, env=sparse_environment)
                git(self.workspace, "sparse-checkout", "set", "--no-cone", *SPARSE_PATTERNS,
                    timeout=600, env=sparse_environment)
                sparse_file.parent.mkdir(exist_ok=True)
                self.install_sparse(sparse_git / "info" / "sparse-checkout", sparse_file,
                                    preparation, install_record)
                git(self.workspace, "config", "--worktree", "core.sparseCheckout", "true", timeout=600)
                git(self.workspace, "config", "--worktree", "core.sparseCheckoutCone", "false", timeout=600)
                if index.exists():
                    if git(self.workspace, "ls-files", "--stage", "-t", "-z") != git(
                            self.workspace, "ls-files", "--stage", "-t", "-z", env=environment):
                        raise ValueError("uncommitted source index differs from prepared metadata")
                else:
                    self.install_prepared(attempt, index)
                record(preparation, dict(identity, state="sparse_ready"))
            if index.with_name("index.lock").exists():
                raise ValueError("source preparation index has an independent Git owner")
            if (tuple(git(self.workspace, "sparse-checkout", "list").splitlines()) != SPARSE_PATTERNS
                    or git(self.workspace, "diff", "--cached", "--name-only", self.revision)
                    or git(self.workspace, "diff", "--name-only", "--diff-filter=MTU")
                    or git(self.workspace, "ls-files", "--others")):
                raise ValueError("unfinished source worktree contains unrecorded edits")
            shutil.copyfile(index, attempt)
            git(self.workspace, "checkout-index", "--all", "--quiet", timeout=600, env=environment)
        self.check_materialized()
        record(checkout, {"revision": self.revision, "branch": self.branch,
                          "sparse_patterns": git(self.workspace, "sparse-checkout", "list").splitlines(),
                          "status": "materialized"})

    def attach_worktree(self, common, ref):
        until = monotonic() + 30
        while True:
            try:
                descriptor = lock(common / "kit-source-worktree.lock")
                break
            except Busy:
                if monotonic() >= until:
                    raise
                sleep(0.1)
        try:
            existing = git(self.root, "for-each-ref", "--format=%(refname) %(objectname)", ref).splitlines()
            wanted = ref + " " + self.revision
            if existing:
                worktrees = git(self.root, "worktree", "list", "--porcelain").splitlines()
                if existing != [wanted] or "branch " + ref in worktrees:
                    raise ValueError("journaled source branch differs from its pin or belongs to another worktree")
                git(self.root, "worktree", "add", "--no-checkout", str(self.workspace), self.branch)
            else:
                git(self.root, "worktree", "add", "--no-checkout", "-b", self.branch, str(self.workspace), self.revision)
        finally:
            os.close(descriptor)

    def install_prepared(self, source, target):
        with tempfile.TemporaryDirectory(prefix="SourceIndex-", dir=target.parent) as staging:
            staged = Path(staging) / target.name
            shutil.copyfile(source, staged)
            os.link(staged, target)

    @staticmethod
    def install_sparse(source, target, preparation, install_record):
        desired = source.read_bytes()
        marker = target.with_name(target.name + ".lock")
        tickets = preparation.with_name(preparation.stem + "SparseLocks")
        active = tickets / "Active.json"
        binding = {"target": str(target), "journal_sha256": digest(install_record)}
        if os.path.lexists(marker):
            if not active.is_file():
                raise ValueError("source sparsity has an existing Git lock; preserve it for inspection")
            ticket = read(active)
            nonce = ticket.get("nonce")
            if not isinstance(nonce, str) or not re.fullmatch(r"[a-f0-9]{32}", nonce):
                raise ValueError("source sparsity has an invalid Git lock journal")
            stage = target.with_name(".kit-sparse-" + nonce)
            owner, started = ticket.get("pid"), ticket.get("process_start")
            if (not (tickets / (nonce + ".json")).is_file() or read(tickets / (nonce + ".json")) != ticket
                    or ticket.get("binding") != binding or ticket.get("phase") != "prepared"
                    or read(preparation) != install_record
                    or type(owner) is not int or owner <= 1 or not isinstance(started, str)
                    or not _sparse_owner_exited(owner, started) or not stage.is_file()
                    or not _matches_sparse_lock(stage, ticket) or not _matches_sparse_lock(marker, ticket)):
                raise ValueError("source sparsity has an existing Git lock; preserve it for inspection")
            archived = target.with_name(".kit-sparse-abandoned-" + nonce)
            if os.path.lexists(archived):
                raise ValueError("source sparsity already has abandoned lock evidence")
            os.rename(marker, archived)
            record(tickets / (nonce + ".Abandoned.json"), {"ticket": ticket, "archive": str(archived)})
        nonce = secrets.token_hex(16)
        stage = target.with_name(".kit-sparse-" + nonce)
        started = process_start(os.getpid(), live=True)
        if started is None:
            raise ValueError("cannot identify the source sparsity lock owner")
        with stage.open("xb") as stream:
            stream.write(desired)
            stream.flush()
            os.fsync(stream.fileno())
        owned = stage.stat()
        ticket = {"binding": binding, "phase": "prepared", "nonce": nonce, "pid": os.getpid(),
                  "process_start": started, "device": owned.st_dev, "inode": owned.st_ino,
                  "bytes_sha256": digest(desired)}
        held = False
        try:
            record(tickets / (nonce + ".json"), ticket)
            record(active, ticket)
            try:
                os.link(stage, marker)
            except FileExistsError as error:
                raise ValueError("source sparsity has an existing Git lock; preserve it for inspection") from error
            held = True
            if read(preparation) != install_record:
                raise ValueError("source sparsity journal changed during preparation")
            current = target.read_bytes() if target.exists() else None
            if current == desired:
                return
            if install_record["inherited_sparse_sha256"] != (digest(current) if current is not None else None):
                raise ValueError("uncommitted source metadata differs from its inherited pin")
            os.replace(marker, target)
            held = False
        finally:
            try:
                if held and os.path.samestat(marker.lstat(), owned):
                    marker.unlink()
            except FileNotFoundError:
                pass
            stage.unlink()
    def check_materialized(self):
        require_metadata(self.workspace)
        for entry in git(self.workspace, "ls-files", "-t", "-z").split("\0"):
            if not entry:
                continue
            path = entry[2:]
            required = not (set(PurePosixPath(path).parts) & DENIED_PARTS) and (
                path.startswith(("src/", "Cli/", "Documentation/", "re/automation/", "re/Playbook/", ".agents/"))
                or path == "AGENTS.md" or (path.startswith("re/solidworks/") and path.endswith((".md", ".py"))))
            if (required or not entry.startswith("S ")) and not os.path.lexists(self.workspace / path):
                raise ValueError("proposal checkout has missing tracked files; preserve it and inspect locally")

    def allowed(self, path, *, write=False):
        if (not isinstance(path, str) or PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts
                or "\\" in path or ":" in path or path not in self.paths):
            raise ValueError("source path is outside tracked repository vocabulary")
        roots = WRITE_ROOTS if write else READ_ROOTS
        if not any(path == prefix or path.startswith(prefix) for prefix in roots):
            raise ValueError("source path is outside investigation scope")
        if set(PurePosixPath(path).parts) & DENIED_PARTS or not path.endswith((".py", ".cs", ".md")):
            raise ValueError("research assets and vendor data remain local")
        target = self.workspace / path
        return safe_path(self.workspace, target)

    def search(self, query, prefix="src/convert/adapters/solidworks/", limit=24):
        public_text(query)
        public_text(prefix)
        if not 1 <= len(query) <= 120 or type(limit) is not int or not 1 <= limit <= 40:
            raise ValueError("source search request is not bounded")
        rows = []
        for path in sorted(self.paths):
            if not path.startswith(prefix):
                continue
            try:
                target = self.allowed(path)
            except ValueError:
                continue
            if not target.is_file() or target.stat().st_size > 256 * 1024:
                continue
            text, hidden = public_source(target.read_text(encoding="utf-8"))
            for index, line in enumerate(text.splitlines(), 1):
                if query.casefold() in line.casefold():
                    rows.append({"path": path, "line": index, "text": line[:400]})
                    if len(rows) == limit:
                        return {"matches": rows, "truncated": True}
        return {"matches": rows, "truncated": False}

    def read(self, path, start=1, lines=160):
        target = self.allowed(path)
        raw = target.read_bytes()
        if len(raw) > 1024 * 1024 or type(start) is not int or start < 1 or type(lines) is not int or not 1 <= lines <= 240:
            raise ValueError("source read exceeds its bounded window")
        text, hidden = public_source(raw.decode("utf-8"))
        content = text.splitlines()
        return {"path": path, "sha256": digest(raw), "start": start, "total_lines": len(content),
                "text": "\n".join(content[start - 1:start - 1 + lines]),
                "local_only_lines": [line for line in hidden if start <= line < start + lines]}

    def edit(self, path, sha256, edits):
        target = self.allowed(path, write=True)
        raw = target.read_bytes()
        if digest(raw) != sha256:
            raise ValueError("source edit requires its current content pin")
        text = raw.decode("utf-8")
        _, hidden = public_source(text)
        rows = text.splitlines(keepends=True)
        if not isinstance(edits, list) or not 1 <= len(edits) <= 12:
            raise ValueError("source edit list is outside bounds")
        occupied = set()
        for edit in edits:
            if set(edit) != {"start", "end", "text"}:
                raise ValueError("source edits require exact start end and text")
            start, end = edit["start"], edit["end"]
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(rows) + 1:
                raise ValueError("source edit span is invalid")
            covered = set(range(start, end))
            if covered & (occupied | set(hidden)):
                raise ValueError("source edit overlaps another edit or local-only data")
            occupied |= covered
            public_text(edit["text"])
            if len(edit["text"].encode()) > 128 * 1024:
                raise ValueError("source edit is oversized")
        for edit in sorted(edits, key=lambda value: value["start"], reverse=True):
            rows[edit["start"] - 1:edit["end"] - 1] = [edit["text"]]
        result = "".join(rows)
        if not result.strip() or len(result.encode()) > 256 * 1024:
            raise ValueError("source deletion or oversized replacement is not allowed")
        if path.endswith(".py"):
            ast.parse(result, filename=path)
        target.write_text(result, encoding="utf-8", newline="\n")
        self.edits[path] = digest(target.read_bytes())
        record(self.directory / "SourceEdits" / (digest(path) + ".json"), {"path": path, "sha256": self.edits[path]})
        return {"status": "staged", "path": path, "sha256": self.edits[path], "verification": "required"}

    def replacements(self):
        values = {}
        for path, expected in self.edits.items():
            raw = self.allowed(path, write=True).read_bytes()
            if digest(raw) != expected:
                raise ValueError("proposal contains an unrecorded external source change")
            values[path] = raw.decode("utf-8")
        return values

    def create_note(self, path, text):
        public_text(text)
        if (not path.startswith(("Documentation/Changes/", "Documentation/Gotchas/")) or
                not path.endswith(".md") or ".." in PurePosixPath(path).parts or "\\" in path or ":" in path
                or not re.fullmatch(r"[A-Z][A-Za-z]*", PurePosixPath(path).stem)
                or len(text.encode()) > 32768):
            raise ValueError("new notes must be bounded maintained change or gotcha entries")
        target = safe_path(self.workspace, self.workspace / path)
        if target.exists() or not target.resolve().is_relative_to(self.workspace.resolve()):
            raise ValueError("new note would overwrite an existing file or escape its worktree")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        self.paths.add(path)
        self.edits[path] = digest(target.read_bytes())
        record(self.directory / "SourceEdits" / (digest(path) + ".json"), {"path": path, "sha256": self.edits[path]})
        return {"status": "created", "path": path, "sha256": self.edits[path]}
