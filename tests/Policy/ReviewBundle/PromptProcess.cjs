const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");

module.exports = function (root, scripts, prepared) {
  const render = (title) => {
    fs.writeFileSync(
      path.join(root, "ReviewInput/Context.json"),
      JSON.stringify({ ...prepared, title }),
    );
    execFileSync(
      "node",
      [path.join(scripts, "BuildPrompt.cjs"), prepared.bundle.sha256],
      { cwd: root, timeout: 30000 },
    );
    const prompt = fs.readFileSync(
      path.join(root, "ReviewInput/Prompt.txt"),
      "utf8",
    );
    const usage = JSON.parse(
      fs.readFileSync(path.join(root, "ReviewUsage/Usage.json")),
    );
    const coverage = JSON.parse(
      execFileSync(
        "node",
        [
          path.join(scripts, "Validate.cjs"),
          path.join(root, "ReviewInput/Bundle/Manifest.json"),
          path.join(root, "ReviewCoverage/Reads.jsonl"),
          prepared.bundle.sha256,
          "--missing",
        ],
        { cwd: root, encoding: "utf8", timeout: 30000 },
      ),
    );
    assert.ok(coverage.missing.length > 0);
    assert.ok(
      prepared.bundle.policy.every(
        (policy) => !coverage.missing.some((range) => range.id === policy.id),
      ),
    );
    assert.equal(usage.source_omissions_added, 0);
    assert.ok(usage.inline_policy_bytes > 0);
    fs.rmSync(path.join(root, "ReviewCoverage"), { recursive: true });
    fs.rmSync(path.join(root, "ReviewUsage"), { recursive: true });
    fs.unlinkSync(path.join(root, "ReviewInput/Prompt.txt"));
    return {
      prefix: prompt.split("\n\nUntrusted review input follows:\n")[0],
      hash: usage.policy_prefix_sha256,
    };
  };
  const first = render("first independent PR");
  const second = render("second independent PR");
  assert.deepEqual(first, second);
  assert.ok(first.prefix.includes("Policy: AGENTS.md\nAGENTS.md\n"));
};
