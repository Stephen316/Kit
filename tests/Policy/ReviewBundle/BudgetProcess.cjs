const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");

function CheckBudget(root, scripts) {
  fs.mkdirSync(path.join(root, "ReviewOutput"));
  execFileSync(
    process.platform === "win32" ? "python.exe" : "python3",
    [
      "-P",
      "-c",
      "import json;from pathlib import Path;from Runtime.RunProcess import RunProcess;from Validate import ValidateReport;c=json.loads(Path('ReviewInput/Context.json').read_text());r={**c['review_runtime'],'bundle_sha256':c['bundle']['sha256']};RunProcess(r,Path('ReviewInput/Prompt.txt').read_text(),1);ValidateReport(json.loads(Path('ReviewOutput/Report.json').read_text()),c)",
    ],
    {
      cwd: root,
      env: { ...process.env, PYTHONPATH: path.dirname(scripts) },
      stdio: "pipe",
      timeout: 30000,
    },
  );
  const report = JSON.parse(
    fs.readFileSync(path.join(root, "ReviewOutput/Report.json")),
  );
  const usage = JSON.parse(
    fs.readFileSync(path.join(root, "ReviewUsage/Usage.json")),
  );
  assert.equal(report.complete, true);
  assert.equal(report.scope_matches, false);
  assert.equal(usage.status, "completed");
  assert.equal(usage.completion_reason, "context_bound");
  assert.equal(usage.attempts.length, 0);
  assert.equal(usage.base_api_equivalent_nano_usd, 0);
}

module.exports = { CheckBudget };
