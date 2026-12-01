const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");

function CheckPlanning(scripts) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "KitPlanningPacket-"));
  const python = process.platform === "win32" ? "python.exe" : "python3";
  try {
    const revision = SeedPlanning(root);
    const inputPath = "Documentation/Planning/Links.json";
    const after = JSON.stringify({ rows: "x".repeat(81000), value: 2 });
    const before = execFileSync("git", ["show", `${revision}:${inputPath}`], {
      cwd: root,
      encoding: "utf8",
    });
    fs.writeFileSync(path.join(root, inputPath), after);
    execFileSync(python, ["re/automation/Planning/Build.py", "--root", root], {
      cwd: root,
      stdio: "pipe",
    });
    for (const args of [
      ["add", "."],
      ["commit", "-qm", "updated planning input"],
    ])
      execFileSync("git", args, { cwd: root, stdio: "pipe" });
    const head = execFileSync("git", ["rev-parse", "HEAD"], {
      cwd: root,
      encoding: "utf8",
    }).trim();
    fs.mkdirSync(path.join(root, "ReviewInput"));
    const result = JSON.parse(
      execFileSync(
        python,
        [
          "-P",
          "-c",
          "import json,sys;from Bundle.BuildBundle import BuildBundle;from Approval.ReadDecision import ReadDecision;r=json.load(sys.stdin);c=json.loads(BuildBundle(**r));c.update(settings={'BlockingPriorities':['P1','P2'],'MinimumScore':4},approval_gate={'passed':True});print(json.dumps({'context':c,'eligible':ReadDecision({'complete':True,'scope_matches':True,'score':5,'findings':[]},c)['eligible']}))",
        ],
        {
          cwd: root,
          encoding: "utf8",
          timeout: 120000,
          maxBuffer: 4194304,
          env: {
            ...process.env,
            PYTHONUTF8: "1",
            PYTHONPATH: path.dirname(scripts),
          },
          input: JSON.stringify({
            Evidence: {
              head_sha: head,
              base_sha: revision,
              merge_base_sha: revision,
            },
            PullData: {
              title: "planning packet",
              body: "bounded planning input change",
              changed_files: 2,
            },
            FileList: [
              { filename: inputPath, status: "modified" },
              {
                filename: "Documentation/Planning/Generated/Tasks.md",
                status: "modified",
              },
            ],
            Settings: {
              PolicyRevision: revision,
              ReviewMode: "adaptive-diff",
              ReviewBudgetCents: 120,
              Model: "fixture",
              ReasoningEffort: "medium",
            },
            RequestId: null,
          }),
        },
      ),
    );
    const context = result.context;
    assert.equal(result.eligible, true);
    assert.equal(context.review_scope.generated_inputs_complete, true);
    assert.equal(context.review_scope.planning_input_files, 1);
    CheckPlanPacket(root, scripts, context, before, after);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

function CheckPlanPacket(root, scripts, context, before, after) {
  const manifest = JSON.parse(
    fs.readFileSync(path.join(root, "ReviewInput/Bundle/Manifest.json")),
  );
  assert.ok(
    manifest.generated.files["Documentation/Planning/Generated/Tasks.md"],
  );
  assert.ok(manifest.scoped_inputs.selected_bytes > 160000);
  assert.ok(manifest.scoped_inputs.selected_bytes <= 512000);
  assert.equal(manifest.scoped_inputs.files[0].before, before);
  assert.equal(manifest.scoped_inputs.files[0].after, after);
  fs.writeFileSync(
    path.join(root, "ReviewInput/Context.json"),
    JSON.stringify(context),
  );
  execFileSync(
    "node",
    [path.join(scripts, "Scoped/BuildScoped.cjs"), context.bundle.sha256],
    { cwd: root, stdio: "pipe" },
  );
  const prompt = fs.readFileSync(
    path.join(root, "ReviewInput/Prompt.txt"),
    "utf8",
  );
  const packet = JSON.parse(
    prompt.split("Untrusted immutable review input:\n")[1],
  );
  assert.equal(packet.planning_inputs.files[0].before, before);
  assert.equal(packet.planning_inputs.files[0].after, after);
  assert.ok(Buffer.byteLength(prompt) <= 1000000);
  execFileSync(
    "node",
    [path.join(scripts, "Scoped/CheckScope.cjs"), context.bundle.sha256],
    { cwd: root, stdio: "pipe" },
  );
}

function SeedPlanning(root) {
  const python = process.platform === "win32" ? "python.exe" : "python3";
  for (const args of [
    ["init", "-q", "--initial-branch=fix/planning-input-fixture"],
    ["config", "user.name", "Planning fixture"],
    ["config", "user.email", "planning@example.invalid"],
  ])
    execFileSync("git", args, { cwd: root, stdio: "pipe" });
  const content = JSON.stringify({ rows: "x".repeat(81000), value: 1 });
  for (const [name, value] of [
    ...[
      "AGENTS.md",
      "Roadmap.md",
      ".agents/skills/standard-pr-practice/SKILL.md",
      "Documentation/Planning/Generated/Deliveries.md",
      "Documentation/Reference/Operations/CadSuccessCriteria.md",
    ].map((name) => [name, "trusted policy fixture\n"]),
    ["Documentation/Planning/Links.json", content],
    [
      "Documentation/Planning/Generated/Manifest.json",
      JSON.stringify({
        SourceHashes: {
          "Documentation/Planning/Links.json": crypto
            .createHash("sha256")
            .update(content)
            .digest("hex"),
        },
      }),
    ],
    [
      "re/automation/Planning/Build.py",
      "from pathlib import Path\nimport sys as SysTools\n# fixture reconstruction binds every output to the supplied immutable planning root\nRootPath = Path(SysTools.argv[SysTools.argv.index('--root') + 1])\n# fixture generated bytes must derive only from the tracked planning input\nTargetPath = RootPath / 'Documentation/Planning/Generated/Tasks.md'\nTargetPath.parent.mkdir(parents=True, exist_ok=True)\nTargetPath.write_text('view\\n' + (RootPath / 'Documentation/Planning/Links.json').read_text(encoding='utf-8'), encoding='utf-8')\n",
    ],
  ]) {
    fs.mkdirSync(path.dirname(path.join(root, name)), { recursive: true });
    fs.writeFileSync(path.join(root, name), value);
  }
  execFileSync(python, ["re/automation/Planning/Build.py", "--root", root], {
    cwd: root,
    stdio: "pipe",
  });
  for (const args of [
    ["add", "."],
    ["commit", "-qm", "trusted planning fixture"],
  ])
    execFileSync("git", args, { cwd: root, stdio: "pipe" });
  return execFileSync("git", ["rev-parse", "HEAD"], {
    cwd: root,
    encoding: "utf8",
  }).trim();
}

module.exports = { CheckPlanning };
