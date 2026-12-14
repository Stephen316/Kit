import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from CodecPatch import git
from GapRepair.Offline import verify_group
from GapRepair.Run import qualification_image
from Investigator.Storage import digest, record
from Investigator.Storage import git as checked_git
from CodecPatch import snapshot


def publication_base(root, base):
    if checked_git(root, "rev-parse", "HEAD") != base:
        raise ValueError("controller revision changed before publication")
    branch = checked_git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    expected = "refs/heads/" + branch
    remote = checked_git(root, "ls-remote", "origin", expected).split()
    if remote != [base, expected]:
        raise ValueError("publish the exact controller branch before publishing its repair child")
    return branch


class Verification:
    def __init__(self, root, base, directory, sources, evidence, image, stop):
        self.root, self.base, self.directory = root, base, directory
        self.sources, self.evidence, self.image, self.stop = sources, evidence, image, stop
        self.verified = {}

    def cohorts(self, gap_id):
        if gap_id not in self.evidence.groups:
            raise ValueError("inspect the selected failure before qualification")
        key = self.evidence.groups[gap_id][0]
        groups = [value for _, value in sorted(self.evidence.groups.items()) if value[0] == key]
        binding = digest([[entry["identity"] for entry in self.evidence.catalogues],
                          [[item[0], item[1], item[2], str(item[3])] for item in groups]])
        return groups, binding

    def verify(self, gap_id):
        if gap_id not in self.evidence.groups:
            raise ValueError("inspect the selected failure before qualification")
        sources = {path: value for path, value in self.sources.replacements().items()
                   if path.startswith("src/convert/adapters/solidworks/")}
        if not sources:
            raise ValueError("qualification needs a staged decoder change")
        groups, evidence_binding = self.cohorts(gap_id)
        image, error = qualification_image(self.root, self.base, self.image, self.directory)
        if error:
            return {"status": "capability_unavailable", "capability": error["status"]}
        with TemporaryDirectory() as temporary:
            tree = Path(temporary)
            snapshot(tree, self.base)
            for path, text in sources.items():
                (tree / path).write_text(text, encoding="utf-8", newline="\n")
            scan = subprocess.run(["docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
                "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534", "--memory=1g", "--cpus=1",
                "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONPATH=/trusted", "--volume", f"{tree}:/candidate:ro",
                "--volume", f"{self.root / 'tools'}:/trusted/tools:ro", "--entrypoint", "python", image,
                "-m", "tools.Donors.CheckReplays", "/candidate/src"], capture_output=True, timeout=120)
            record(self.directory / "DonorScan.json", {"exit_code": scan.returncode, "source_sha256": digest(sources)})
            if scan.returncode:
                return {"status": "donor_scan_rejected", "native_acceptance": "not_established"}
        seal = digest([gap_id, sources, image, self.base, evidence_binding])
        outcomes = [verify_group(key, group, cases, store, sources, image, self.base, self.stop)
                    for key, group, cases, store in groups]
        complete = all(value["coverage_complete"] for value in outcomes)
        status = ("refuted" if any(value["status"] == "refuted" for value in outcomes) else
                  "offline_candidate" if complete and all(value["status"] == "offline_candidate" for value in outcomes)
                  else "needs_evidence")
        result = {"status": status, "cohorts": outcomes, "coverage_complete": complete,
                  "archives": [row for value in outcomes for row in value["archives"]],
                  "evidence_sha256": evidence_binding}
        record(self.directory / "Verification" / (seal + ".json"), result)
        if result["status"] == "offline_candidate" and result["coverage_complete"]:
            self.verified[gap_id] = {"seal": seal, "source_sha256": digest(sources), "evidence_sha256": evidence_binding}
            record(self.directory / "Verified.json", self.verified)
        return {"status": result["status"], "verification_id": seal,
                "archives_checked": len(result.get("archives", [])),
                "coverage_complete": result.get("coverage_complete", False),
                "native_acceptance": "not_established", "portable_complete": False}

    def publish(self, gap_id, title, body):
        from Investigator.Privacy import public_text

        public_text(title)
        public_text(body)
        sources = {path: value for path, value in self.sources.replacements().items()
                   if path.startswith("src/convert/adapters/solidworks/")}
        if gap_id not in self.verified or self.verified[gap_id]["source_sha256"] != digest(sources):
            raise ValueError("publishing needs current successful isolated decoder verification")
        if self.verified[gap_id]["evidence_sha256"] != self.cohorts(gap_id)[1]:
            raise ValueError("new evidence requires fresh independent qualification")
        notes = [path for path in self.sources.edits if path.startswith("Documentation/Changes/")]
        if not notes:
            raise ValueError("repair PR requires a maintained change entry")
        paths = sorted(self.sources.edits)
        if any(not path.startswith(("src/convert/adapters/solidworks/", "Documentation/Changes/", "Documentation/Gotchas/")) for path in paths):
            raise ValueError("publication only qualifies decoder edits and their documentation")
        if checked_git(self.sources.workspace, "rev-parse", "HEAD") != self.base:
            raise ValueError("repair worktree has changed since its pinned base")
        if checked_git(self.sources.workspace, "branch", "--show-current") != self.sources.branch:
            raise ValueError("repair publication must remain on its owned task branch")
        if checked_git(self.sources.workspace, "diff", "--cached", "--name-only"):
            raise ValueError("repair index contains preexisting staged changes")
        controller_branch = publication_base(self.root, self.base)
        checked_git(self.sources.workspace, "add", "--", *paths)
        checked_git(self.sources.workspace, "diff", "--cached", "--check")
        checked_git(self.sources.workspace, "-c", "commit.gpgsign=false", "commit", "-m", "fix(solidworks): apply verified research candidate")
        checked_git(self.sources.workspace, "push", "--no-verify", "origin", self.sources.branch)
        description = self.directory / "PullRequest.md"
        description.write_text(body + "\n\nIsolated saved-file qualification passed. Native and portable conversion acceptance remain unestablished.\n", encoding="utf-8")
        reply = subprocess.check_output(["gh", "pr", "create", "--repo", "TryUniCAD/Kit", "--head", self.sources.branch,
                                         "--base", controller_branch, "--title", title,
                                         "--body-file", str(description)], cwd=self.sources.workspace, text=True, timeout=60)
        result = {"status": "pull_request_created", "url": reply.strip(),
                  "head": checked_git(self.sources.workspace, "rev-parse", "HEAD")}
        record(self.directory / "PullRequest.json", result)
        return result
