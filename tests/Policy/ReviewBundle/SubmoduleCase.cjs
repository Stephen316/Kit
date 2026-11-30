const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");

module.exports = async function (root, scripts, python, registry, preparation) {
  const git = (args) =>
    execFileSync("git", args, {
      cwd: root,
      encoding: "utf8",
      timeout: 30000,
    }).trim();
  const original = fs.readFileSync(path.join(root, "Request.json"), "utf8");
  const request = JSON.parse(original);
  const index = git(["write-tree"]);
  try {
    git(["read-tree", request.Evidence.merge_base_sha]);
    git([
      "update-index",
      "--add",
      "--cacheinfo",
      "160000",
      "1".repeat(40),
      "UpdatedSubmodule",
    ]);
    git([
      "update-index",
      "--add",
      "--cacheinfo",
      "160000",
      "2".repeat(40),
      "RemovedSubmodule",
    ]);
    const before = git([
      "commit-tree",
      git(["write-tree"]),
      "-p",
      request.Evidence.merge_base_sha,
      "-m",
      "submodule before",
    ]);
    git([
      "update-index",
      "--add",
      "--cacheinfo",
      "160000",
      "3".repeat(40),
      "UpdatedSubmodule",
    ]);
    git([
      "update-index",
      "--add",
      "--cacheinfo",
      "160000",
      "4".repeat(40),
      "AddedSubmodule",
    ]);
    git(["update-index", "--force-remove", "RemovedSubmodule"]);
    const after = git([
      "commit-tree",
      git(["write-tree"]),
      "-p",
      before,
      "-m",
      "submodule after",
    ]);
    request.Evidence = {
      head_sha: after,
      base_sha: before,
      merge_base_sha: before,
    };
    request.Settings.PolicyRevision = before;
    fs.writeFileSync(path.join(root, "Request.json"), JSON.stringify(request));
    fs.mkdirSync(path.join(root, "ReviewInput"));
    const context = JSON.parse(
      execFileSync(python, ["-c", preparation, registry], {
        cwd: root,
        encoding: "utf8",
        env: { ...process.env, PYTHONPATH: path.dirname(scripts) },
        timeout: 120000,
      }),
    );
    assert.equal(context.changed_file_count, 3);
    assert.equal(context.input_complete, false);
    assert.equal(context.omitted_file_count, 3);
    assert.deepEqual(
      context.files.map((file) => [file.path, file.status]),
      [
        ["AddedSubmodule", "added"],
        ["RemovedSubmodule", "removed"],
        ["UpdatedSubmodule", "modified"],
      ],
    );
    assert.ok(
      context.bundle.required_unavailable.every(
        (entry) =>
          entry.type === "commit" && entry.unavailable.includes("submodule"),
      ),
    );
    assert.ok(
      context.bundle.required_unavailable.some(
        (entry) => entry.oid === "1".repeat(40),
      ),
    );
    assert.ok(
      context.bundle.required_unavailable.some(
        (entry) => entry.oid === "3".repeat(40),
      ),
    );
    const receipt = path.join(root, "SubmoduleReads.jsonl");
    fs.writeFileSync(
      receipt,
      JSON.stringify({ manifest: context.bundle.sha256 }) + "\n",
    );
    assert.throws(() =>
      execFileSync(
        "node",
        [
          path.join(scripts, "Validate.cjs"),
          path.join(root, "ReviewInput/Bundle/Manifest.json"),
          receipt,
          context.bundle.sha256,
        ],
        { cwd: root, stdio: "pipe", timeout: 30000 },
      ),
    );
  } finally {
    git(["read-tree", index]);
    fs.writeFileSync(path.join(root, "Request.json"), original);
    fs.rmSync(path.join(root, "ReviewInput"), { recursive: true, force: true });
  }
};
