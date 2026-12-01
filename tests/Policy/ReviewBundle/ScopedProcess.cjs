const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { CheckEvidence } = require("./ScopedEvidence.cjs");
const root = fs.mkdtempSync(path.join(os.tmpdir(), "KitScopedReview-"));
const scripts = path.resolve(process.argv[2]);
const run = (args) =>
  execFileSync("node", [path.join(scripts, args[0]), ...args.slice(1)], {
    cwd: root,
    encoding: "utf8",
    stdio: "pipe",
  });
const git = (args) =>
  execFileSync("git", args, {
    cwd: root,
    encoding: "utf8",
    stdio: "pipe",
  }).trim();
const write = (name, value) => {
  fs.mkdirSync(path.dirname(path.join(root, name)), { recursive: true });
  fs.writeFileSync(path.join(root, name), value);
};
try {
  git(["init", "-q", "--initial-branch=fix/scoped-review-fixture"]);
  git(["config", "user.name", "Scoped fixture"]);
  git(["config", "user.email", "scope@example.invalid"]);
  for (const name of [
    "AGENTS.md",
    "Roadmap.md",
    ".agents/skills/standard-pr-practice/SKILL.md",
    "Documentation/Planning/Generated/Tasks.md",
    "Documentation/Planning/Generated/Deliveries.md",
    "Documentation/Reference/Operations/CadSuccessCriteria.md",
  ])
    write(name, "trusted policy fixture\n");
  write("AGENTS.md", "trusted policy fixture\n".repeat(7000));
  write("Receipt.md", "immutable fixture acceptance receipt\n");
  write("LargeReceipt.md", "receipt content\n".repeat(8000));
  write("Source.py", "before\n");
  write(
    "Documentation/Planning/Generated/Manifest.json",
    '{"SourceHashes":{}}',
  );
  write("re/automation/Planning/Build.py", "print('trusted fixture')\n");
  write("Evidence/Previous.json", "acceptance row\n".repeat(20000));
  write(".gitattributes", "LegacyTail.txt diff\n");
  write(
    "LegacyTail.txt",
    Buffer.concat([
      Buffer.from("before\n" + "same\n".repeat(100)),
      Buffer.from([0xe9, 0x0a]),
    ]),
  );
  git(["add", "."]);
  git(["commit", "-qm", "before"]);
  const before = git(["rev-parse", "HEAD"]);
  write("Source.py", "after\n".repeat(20000));
  write(
    "Documentation/Planning/Generated/Tasks.md",
    "view row\n".repeat(12000),
  );
  write("re/automation/Planning/Build.py", "print('changed fixture')\n");
  git(["mv", "Evidence/Previous.json", "Notes.txt"]);
  write(
    "LegacyTail.txt",
    Buffer.concat([
      Buffer.from("after\n" + "same\n".repeat(100)),
      Buffer.from([0xe9, 0x0a]),
    ]),
  );
  write("Security.py", "permission = restricted\n");
  write("Legacy.txt", Buffer.from([0x63, 0x61, 0x66, 0xe9, 0x0a]));
  write("Unicode.txt", "caf\u00e9\n".repeat(500));
  write("Oversized.txt", Buffer.alloc(134217729, 0x78));
  write("Native.SLDPRT", Buffer.from([0, 1, 2, 3]));
  write("Evidence/Acceptance.json", "x".repeat(100000) + "\n");
  write("Measurements.json", JSON.stringify({ rows: "x".repeat(100000) }));
  write("Results.json", JSON.stringify({ rows: "x".repeat(100000) }));
  write("LongLine.py", "x".repeat(100000) + "\n");
  write(
    "Documentation/Planning/Generated/Unsupported.md",
    "unverified\n".repeat(20000),
  );
  git(["add", "."]);
  git([
    "update-index",
    "--add",
    "--cacheinfo",
    "160000",
    "1".repeat(40),
    "MissingModule",
  ]);
  git(["commit", "-qm", "after"]);
  const head = git(["rev-parse", "HEAD"]);
  const evidence = { head_sha: head, base_sha: before, merge_base_sha: before };
  write(
    "Request.json",
    JSON.stringify({
      Evidence: evidence,
      Settings: {
        PolicyRevision: before,
        ReviewMode: "adaptive-diff",
        ReviewBudgetCents: 120,
      },
      FileList: [
        { filename: "Source.py", status: "modified" },
        { filename: "Security.py", status: "added" },
      ],
    }),
  );
  CheckEvidence(
    root,
    scripts,
    JSON.parse(fs.readFileSync(path.join(root, "Request.json"))),
  );
  fs.mkdirSync(path.join(root, "ReviewInput"));
  const summary = JSON.parse(
    run(["Collect.cjs", "Request.json", "ReviewInput/Bundle"]),
  );
  const scope = summary.review_scope;
  assert.equal(scope.mode, "adaptive-diff");
  assert.equal(scope.files[0].path, "Security.py");
  assert.ok(scope.selected_bytes <= 36000);
  assert.ok(scope.files.some((entry) => entry.truncated));
  const context = {
    evidence,
    title: "bounded change",
    body: "fixture\n".repeat(400) + "required acceptance at the end",
    review_scope: scope,
    review_runtime: { budget_cents: 120, target_cents: 20 },
    bundle: summary,
    input_complete: true,
    files: summary.files,
  };
  write("ReviewInput/Context.json", JSON.stringify(context));
  assert.throws(() => run(["Scoped/BuildScoped.cjs", "0".repeat(64)]));
  run(["Scoped/BuildScoped.cjs", summary.sha256]);
  const prompt = fs.readFileSync(
    path.join(root, "ReviewInput/Prompt.txt"),
    "utf8",
  );
  assert.ok(Buffer.byteLength(prompt) <= 1000000);
  assert.ok(scope.budget.can_run);
  assert.ok(Buffer.byteLength(prompt) <= scope.budget.prompt_limit_bytes);
  assert.equal(scope.budget.reserved_output_units, 300000);
  assert.ok(scope.budget.run_units < 1200000);
  assert.ok(prompt.includes("permission = restricted"));
  assert.ok(prompt.includes("Policy: AGENTS.md\ntrusted policy fixture"));
  assert.ok(prompt.includes('"policy_complete":true'));
  assert.ok(prompt.includes("required acceptance at the end"));
  assert.ok(prompt.includes('"description_complete":true'));
  assert.match(prompt, /never claim excluded material was reviewed/);
  assert.equal(
    JSON.parse(run(["Scoped/CheckScope.cjs", summary.sha256])).complete,
    true,
  );
  write("ReviewInput/Prompt.txt", prompt + "tampered");
  assert.throws(() => run(["Scoped/CheckScope.cjs", summary.sha256]));
  write("ReviewInput/Prompt.txt", prompt);
  context.review_scope = { ...scope, selected_files: 0 };
  write("ReviewInput/Context.json", JSON.stringify(context));
  assert.throws(() => run(["Scoped/CheckScope.cjs", summary.sha256]));
  context.review_scope = scope;
  context.review_runtime = {
    ...context.review_runtime,
    model: "gpt-6.1-terra",
    reasoning_effort: "medium",
    service_tier: "default",
  };
  write("ReviewInput/Context.json", JSON.stringify(context));
  if (process.platform !== "win32") {
    const python = process.platform === "win32" ? "python.exe" : "python3";
    write(
      "docker",
      "#!/usr/bin/env python3\n" +
        fs.readFileSync(
          path.resolve(__dirname, "../ReviewRuntime/ScopedTransport.py"),
          "utf8",
        ),
    );
    fs.chmodSync(path.join(root, "docker"), 0o700);
    fs.mkdirSync(path.join(root, "ReviewOutput"));
    const initialUsage = fs.readFileSync(
      path.join(root, "ReviewUsage/Usage.json"),
    );
    for (const scenario of [
      "success",
      "budget",
      "token",
      "blocking",
      "approved",
      "partial",
      "provider",
      "timeout",
    ]) {
      fs.rmSync(path.join(root, "ReviewOutput/Report.json"), { force: true });
      fs.writeFileSync(path.join(root, "ReviewUsage/Usage.json"), initialUsage);
      const runtime = {
        ...context.review_runtime,
        review_mode: "adaptive-diff",
        bundle_sha256: summary.sha256,
      };
      execFileSync(
        python,
        [
          "-P",
          "-c",
          "import json,os,sys;from Runtime.RunProcess import RunProcess;RunProcess(json.loads(sys.argv[1]),sys.stdin.read(),0.1 if os.environ['KIT_SCOPED_CASE']=='timeout' else 30)",
          JSON.stringify(runtime),
        ],
        {
          cwd: root,
          stdio: "pipe",
          timeout: 60000,
          input: prompt,
          env: {
            ...process.env,
            PATH: root + path.delimiter + process.env.PATH,
            PYTHONPATH: path.dirname(scripts),
            GITHUB_RUN_ID: "1",
            GITHUB_RUN_ATTEMPT: "1",
            REVIEW_BUDGET_CENTS: "120",
            KIT_SCOPED_CASE: scenario,
          },
        },
      );
      execFileSync(
        python,
        [
          path.join(scripts, "../Validate.py"),
          "ReviewOutput/Report.json",
          "ReviewInput/Context.json",
        ],
        { cwd: root, stdio: "pipe" },
      );
      const report = JSON.parse(
        fs.readFileSync(path.join(root, "ReviewOutput/Report.json")),
      );
      assert.equal(report.complete, true);
      const usage = JSON.parse(
        fs.readFileSync(path.join(root, "ReviewUsage/Usage.json")),
      );
      assert.equal(usage.status, "completed");
      assert.equal(usage.attempts.length, 1);
      if (scenario === "success" || scenario === "approved") {
        assert.equal(report.score, 5);
        assert.equal(report.scope_matches, true);
      }
      if (
        ["budget", "token", "partial", "provider", "timeout"].includes(scenario)
      ) {
        assert.equal(report.score, 3);
        assert.equal(report.scope_matches, false);
      }
      if (scenario === "blocking")
        assert.equal(report.findings[0].priority, "P2");
    }
  }
  require("./PlanningInputProcess.cjs").CheckPlanning(scripts);
  process.stdout.write(
    "scoped collector prompt delivery and tamper process checks passed\n",
  );
} finally {
  fs.rmSync(root, { recursive: true, force: true });
}
