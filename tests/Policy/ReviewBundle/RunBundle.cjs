const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const readline = require("node:readline");
const { execFileSync, spawn } = require("node:child_process");
const assert = require("node:assert/strict");

async function RunBundle(ContainerCheck = async () => {}) {
  const scripts = path.resolve(
    __dirname,
    "../../../.github/scripts/Review/Bundle",
  );
  assert.equal(path.resolve(process.argv[2]), scripts);
  const checkoutPython = path.resolve(
    __dirname,
    process.platform === "win32"
      ? "../../../.venv/Scripts/python.exe"
      : "../../../.venv/bin/python",
  );
  const python = fs.existsSync(checkoutPython)
    ? checkoutPython
    : process.platform === "win32"
      ? "python"
      : "python3";
  const root = fs.mkdtempSync(
    path.join(
      process.env.KIT_BUNDLE_TEMP_ROOT || os.tmpdir(),
      "KitReviewBundle-",
    ),
  );
  const git = (args) =>
    execFileSync("git", args, {
      cwd: root,
      encoding: "utf8",
      timeout: 30000,
    }).trim();
  const write = (name, content) => {
    fs.mkdirSync(path.dirname(path.join(root, name)), { recursive: true });
    fs.writeFileSync(path.join(root, name), content);
  };
  const collect = (name) =>
    JSON.parse(
      execFileSync(
        "node",
        [path.join(scripts, "Collect.cjs"), "Request.json", name],
        { cwd: root, encoding: "utf8", timeout: 120000 },
      ),
    );
  const validate = (folder, receipt, digest) =>
    execFileSync(
      "node",
      [
        path.join(scripts, "Validate.cjs"),
        path.join(root, folder, "Manifest.json"),
        receipt,
        digest,
      ],
      {
        cwd: root,
        encoding: "utf8",
        timeout: 30000,
        stdio: ["pipe", "pipe", "pipe"],
      },
    );
  try {
    git(["init", "-q"]);
    git(["config", "user.name", "Bundle process"]);
    git(["config", "user.email", "bundle@example.invalid"]);
    for (const name of [
      "AGENTS.md",
      "Roadmap.md",
      ".agents/skills/standard-pr-practice/SKILL.md",
      "Documentation/Planning/Generated/Tasks.md",
      "Documentation/Planning/Generated/Deliveries.md",
      "Documentation/Reference/Operations/CadSuccessCriteria.md",
    ])
      write(name, `${name}\n`);
    write("Old.py", "shared line\n".repeat(30) + "before rename\n");
    write("Deleted.py", "deleted source\n");
    write("Unicode-µ.md", "unicode path fixture\n");
    write("UnrelatedLarge.bin", "");
    fs.truncateSync(path.join(root, "UnrelatedLarge.bin"), 134217729);
    git(["add", "."]);
    git(["commit", "-qm", "before"]);
    const before = git(["rev-parse", "HEAD"]);
    const files = [];
    for (let index = 0; index < 82; index++) {
      const filename = `Source/File${index}.py`;
      write(filename, `${index}\n` + "ordinary complete source\n".repeat(1000));
      files.push({ filename, status: "added" });
    }
    write("Large.md", "µ".repeat(85001));
    files.push({ filename: "Large.md", status: "added" });
    write("Escaped.md", "\u0001".repeat(4096));
    files.push({ filename: "Escaped.md", status: "added" });
    write("Evidence.bin", Buffer.from([0, 255, 13, 10]));
    files.push({ filename: "Evidence.bin", status: "added" });
    git(["mv", "Old.py", "Renamed.py"]);
    write("Renamed.py", "shared line\n".repeat(30) + "after rename\n");
    files.push({
      filename: "Renamed.py",
      previous_filename: "Old.py",
      status: "renamed",
    });
    git(["rm", "-q", "Deleted.py"]);
    files.push({ filename: "Deleted.py", status: "removed" });
    git(["add", "."]);
    git(["commit", "-qm", "after"]);
    const head = git(["rev-parse", "HEAD"]);
    write("Renamed.py", "independent target destination\n");
    git(["add", "Renamed.py"]);
    git(["commit", "-qm", "target destination"]);
    const target = git(["rev-parse", "HEAD"]);
    write(
      "Request.json",
      JSON.stringify({
        Evidence: { merge_base_sha: before, base_sha: target, head_sha: head },
        Settings: { PolicyRevision: before },
        FileList: files,
      }),
    );
    assert.throws(() =>
      execFileSync(
        "node",
        [path.join(scripts, "Collect.cjs"), "Request.json", "../EscapedBundle"],
        { cwd: root, stdio: ["pipe", "pipe", "pipe"], timeout: 30000 },
      ),
    );
    const summary = collect("Bundle");
    assert.equal(summary.files.length, 87);
    const renamed = summary.files.find((file) => file.path === "Renamed.py");
    assert.ok(renamed.sources.target_destination);
    const renameManifest = JSON.parse(
      fs.readFileSync(path.join(root, "Bundle/Manifest.json"), "utf8"),
    );
    assert.ok(
      renameManifest.required.includes(renamed.sources.target_destination),
    );
    assert.ok(summary.bytes > 900000);
    assert.equal(summary.required_unavailable_count, 0);
    const manifest = JSON.parse(
      fs.readFileSync(path.join(root, "Bundle/Manifest.json")),
    );
    assert.ok(
      Object.values(manifest.blobs).some((blob) => blob.bytes > 160000),
    );
    const unavailable = manifest.entries.find(
      (entry) => entry.path === "UnrelatedLarge.bin",
    );
    assert.match(unavailable.unavailable, /128 MiB/);
    assert.equal(manifest.blobs[unavailable.oid].bytes, 134217729);
    const receipt = path.join(root, "Reads.jsonl");
    const child = spawn(
      "node",
      [
        path.join(scripts, "Reader.cjs"),
        path.join(root, "Bundle"),
        receipt,
        summary.sha256,
      ],
      { cwd: root, stdio: ["pipe", "pipe", "pipe"] },
    );
    let sequence = 0;
    const pending = new Map();
    readline.createInterface({ input: child.stdout }).on("line", (line) => {
      const result = JSON.parse(line);
      if (typeof result.id !== "number" || !Number.isSafeInteger(result.id))
        throw new Error("invalid reader response id");
      const done = pending.get(result.id);
      if (typeof done !== "function")
        throw new Error("unexpected reader response id");
      pending.delete(result.id);
      done(result);
    });
    const call = (method, params) =>
      new Promise((resolve) => {
        const id = ++sequence;
        pending.set(id, resolve);
        child.stdin.write(
          JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n",
        );
      });
    assert.ok((await call("initialize", {})).result.capabilities.tools);
    assert.ok((await call("tools/list", {})).result.tools.length > 0);
    require("./CheckStartup.cjs").CheckStartup(
      fs.readFileSync(receipt, "utf8"),
      summary.sha256,
    );
    assert.throws(() =>
      require("./CheckStartup.cjs").CheckStartup(
        fs.readFileSync(receipt, "utf8"),
        "0".repeat(64),
      ),
    );
    const unicodePath = manifest.entries.find(
      (entry) => entry.path === "Unicode-µ.md",
    );
    assert.ok(unicodePath);
    const unicodeRead = JSON.parse(
      (
        await call("tools/call", {
          name: "read",
          arguments: { id: unicodePath.id, start: 0, length: 65536 },
        })
      ).result.content[0].text,
    );
    assert.equal(unicodeRead.text, "unicode path fixture\n");
    assert.equal(unicodeRead.encoding, "utf8");
    assert.equal(Object.hasOwn(unicodeRead, "content"), false);
    assert.throws(() =>
      require("./CheckStartup.cjs").CheckStartup(
        fs.readFileSync(receipt, "utf8"),
        summary.sha256,
      ),
    );

    assert.ok(
      (
        await call("tools/call", {
          name: "read",
          arguments: { id: unavailable.id, start: 0, length: 65536 },
        })
      ).error,
    );
    assert.equal((await call("tools/list", {})).result.tools.length, 4);
    let referenceCursor = 0;
    const references = [];
    do {
      const found = JSON.parse(
        (
          await call("tools/call", {
            name: "references",
            arguments: {
              query: "ordinary complete source",
              revision: head,
              start: referenceCursor,
            },
          })
        ).result.content[0].text,
      );
      references.push(...found.hits);
      referenceCursor = found.next;
    } while (referenceCursor !== null);
    assert.equal(new Set(references.map((entry) => entry.id)).size, 82);
    const listing = await call("tools/call", {
      name: "inventory",
      arguments: { start: 0, query: "Large.md", revision: head },
    });
    const large = JSON.parse(listing.result.content[0].text).entries[0];
    assert.equal(large.path, "Large.md");
    assert.ok(
      (
        await call("tools/call", {
          name: "read",
          arguments: { id: "../../auth/auth.json", start: 0, length: 100 },
        })
      ).error,
    );
    assert.ok(
      (
        await call("tools/call", {
          name: "read",
          arguments: { id: large.id, start: 0, length: 65537 },
        })
      ).error,
    );
    const first = JSON.parse(
      (
        await call("tools/call", {
          name: "read",
          arguments: { id: large.id, start: 0, length: 4095 },
        })
      ).result.content[0].text,
    );
    const largePage = JSON.parse(
      (
        await call("tools/call", {
          name: "read",
          arguments: { id: large.id, start: 0, length: 65536 },
        })
      ).result.content[0].text,
    );
    assert.equal(largePage.end, 65536);
    assert.equal(Buffer.byteLength(largePage.text), 65536);
    assert.equal(first.end, 4094);
    assert.equal(first.text, "µ".repeat(2047));
    assert.throws(() => validate("Bundle", receipt, summary.sha256));
    const completed = new Set();
    for (const id of manifest.required) {
      const entry = manifest.entries.find((entry) => entry.id === id);
      if (completed.has(entry.oid)) continue;
      let offset = 0;
      do {
        const response = await call("tools/call", {
          name: "read",
          arguments: { id, start: offset, length: 65536 },
        });
        assert.equal(response.error, undefined);
        assert.ok(Buffer.byteLength(response.result.content[0].text) <= 98304);
        const content = JSON.parse(response.result.content[0].text);
        assert.equal(
          (content.encoding === "utf8"
            ? Buffer.from(content.text, "utf8")
            : Buffer.from(content.content, "base64")
          ).length,
          content.end - content.start,
        );
        offset = content.next;
      } while (offset !== null);
      completed.add(entry.oid);
    }
    child.stdin.end();
    await new Promise((resolve) => child.on("exit", resolve));
    assert.equal(
      JSON.parse(validate("Bundle", receipt, summary.sha256)).complete,
      true,
    );
    fs.mkdirSync(path.join(root, "ReviewInput"), { recursive: true });
    const preparation = [
      "import json,sys",
      "from Bundle.ReadChanges import ReadChanges",
      "from Bundle.BuildBundle import BuildBundle",
      "request=json.load(open('Request.json'))",
      "settings=json.load(open(sys.argv[1]))['AccountReview']",
      "settings['PolicyRevision']=request['Settings']['PolicyRevision']",
      "settings['ReviewMode']='full-source'",
      "files=ReadChanges(request['Evidence'])",
      "print(BuildBundle(request['Evidence'],{'title':'Complete source process','body':'Process boundary fixture','changed_files':999},files,settings,None))",
    ].join("\n");
    const registry = path.resolve(
      scripts,
      "../../../../.agents/skills/standard-pr-practice/ReviewBot.json",
    );
    const prepared = JSON.parse(
      execFileSync(python, ["-c", preparation, registry], {
        cwd: root,
        encoding: "utf8",
        env: { ...process.env, PYTHONPATH: path.dirname(scripts) },
        timeout: 120000,
      }),
    );
    assert.equal(prepared.changed_file_count, 87);
    assert.equal(prepared.forge_changed_file_count, 999);
    assert.equal(prepared.input_complete, true);
    assert.equal(prepared.omitted_file_count, 0);
    assert.ok(
      prepared.files.some(
        (file) => file.path === "Renamed.py" && file.previous_path === "Old.py",
      ),
    );
    assert.ok(prepared.bundle.required > 80);
    require("./PromptProcess.cjs")(root, scripts, prepared);
    fs.rmSync(path.join(root, "ReviewInput"), { recursive: true, force: true });
    const originalRequest = fs.readFileSync(
      path.join(root, "Request.json"),
      "utf8",
    );
    const oversizedRequest = JSON.parse(originalRequest);
    oversizedRequest.FileList = [
      { filename: "UnrelatedLarge.bin", status: "modified" },
    ];
    write("Request.json", JSON.stringify(oversizedRequest));
    const oversized = collect("RequiredOversized");
    assert.equal(oversized.required_unavailable_count, 1);
    const oversizedReceipt = path.join(root, "OversizedReads.jsonl");
    fs.writeFileSync(
      oversizedReceipt,
      JSON.stringify({ manifest: oversized.sha256 }) + "\n",
    );
    assert.throws(() =>
      validate("RequiredOversized", oversizedReceipt, oversized.sha256),
    );
    const forged = fs.readFileSync(receipt, "utf8").trim().split("\n");
    forged[0] = JSON.stringify({ manifest: oversized.sha256 });
    forged.push(
      JSON.stringify({ id: unavailable.id, start: 0, end: 134217729 }),
    );
    fs.writeFileSync(oversizedReceipt, forged.join("\n") + "\n");
    assert.throws(() =>
      validate("RequiredOversized", oversizedReceipt, oversized.sha256),
    );
    fs.mkdirSync(path.join(root, "ReviewInput"));
    const unavailableContext = JSON.parse(
      execFileSync(
        python,
        [
          "-c",
          preparation.replace(
            "files=ReadChanges(request['Evidence'])",
            "files=request['FileList']",
          ),
          registry,
        ],
        {
          cwd: root,
          encoding: "utf8",
          env: { ...process.env, PYTHONPATH: path.dirname(scripts) },
          timeout: 120000,
        },
      ),
    );
    assert.equal(unavailableContext.input_complete, false);
    assert.equal(unavailableContext.omitted_file_count, 1);
    fs.rmSync(path.join(root, "ReviewInput"), { recursive: true, force: true });

    fs.writeFileSync(path.join(root, "Request.json"), originalRequest);
    await require("./SubmoduleCase.cjs")(
      root,
      scripts,
      python,
      registry,
      preparation,
    );
    if (
      process.env.KIT_DIRECT_CODEX &&
      process.env.KIT_DIRECT_CODEX !== "codex" &&
      process.env.KIT_DIRECT_CODEX !== "/Users/jdharc/.local/bin/codex"
    )
      throw new Error("unsupported codex executable");
    if (process.env.KIT_DIRECT_CODEX && process.env.KIT_DIRECT_CATALOG) {
      const request = JSON.parse(
        fs.readFileSync(path.join(root, "Request.json")),
      );
      request.FileList = files.filter((file) =>
        ["Large.md", "Escaped.md", "Evidence.bin"].includes(file.filename),
      );
      write("Request.json", JSON.stringify(request));
      const direct = collect("DirectBundle");
      fs.mkdirSync(path.join(root, "DirectAuth"));
      const directReceipt = await require("./DirectClient.cjs")(
        root,
        scripts,
        direct,
        process.env.KIT_DIRECT_CATALOG,
        process.env.KIT_DIRECT_DOCKER === "1"
          ? "container"
          : process.env.KIT_DIRECT_CODEX === "codex"
            ? "installed"
            : "local",
      );
      assert.equal(
        JSON.parse(validate("DirectBundle", directReceipt, direct.sha256))
          .complete,
        true,
      );
      const directEvidence = fs.readFileSync(directReceipt, "utf8");
      if (process.env.KIT_DIRECT_DOCKER === "1") {
        for (const scenario of ["incomplete", "exhausted"]) {
          const scenarioRoot = fs.mkdtempSync(path.join(root, "Scenario-"));
          fs.cpSync(
            path.join(root, "DirectBundle"),
            path.join(scenarioRoot, "DirectBundle"),
            { recursive: true },
          );
          fs.mkdirSync(path.join(scenarioRoot, "DirectAuth"));
          const partial = await require("./DirectClient.cjs")(
            scenarioRoot,
            scripts,
            direct,
            process.env.KIT_DIRECT_CATALOG,
            "container",
            scenario,
          );
          if (scenario === "exhausted")
            assert.throws(() =>
              validate("DirectBundle", partial, direct.sha256),
            );
          else
            assert.equal(
              JSON.parse(validate("DirectBundle", partial, direct.sha256))
                .complete,
              true,
            );
        }
      }
      const truncated = path.join(root, "DirectTruncated.jsonl");
      fs.writeFileSync(
        truncated,
        directEvidence.split("\n").slice(0, -3).join("\n") + "\n",
      );
      assert.throws(() => validate("DirectBundle", truncated, direct.sha256));
      request.FileList = files;
      write("Request.json", JSON.stringify(request));
    }
    await ContainerCheck({
      root,
      scripts,
      large,
      summary,
      registry,
      python,
      files,
      write,
      collect,
      validate,
    });
    const second = collect("BundleAgain");
    assert.equal(second.sha256, summary.sha256);
    const cached = path.join(root, "ReviewBlobCache", large.oid);
    fs.chmodSync(cached, 0o600);
    fs.writeFileSync(cached, "corrupt cache");
    assert.equal(collect("BundleRebuilt").sha256, summary.sha256);
    assert.throws(() => validate("Bundle", receipt, "0".repeat(64)));
    const broken = path.join(root, "Missing.jsonl");
    fs.writeFileSync(
      broken,
      fs.readFileSync(receipt, "utf8").split("\n").slice(0, 2).join("\n") +
        "\n",
    );
    assert.throws(() => validate("Bundle", broken, summary.sha256));
    const bytes = path.join(root, "Bundle/blobs", large.oid);
    fs.chmodSync(bytes, 0o600);
    fs.writeFileSync(bytes, "tampered bundle");
    const rejected = execFileSync(
      "node",
      [
        path.join(scripts, "Reader.cjs"),
        path.join(root, "Bundle"),
        path.join(root, "Tampered.jsonl"),
        summary.sha256,
      ],
      {
        cwd: root,
        input:
          JSON.stringify({
            jsonrpc: "2.0",
            id: 1,
            method: "tools/call",
            params: {
              name: "read",
              arguments: { id: large.id, start: 0, length: 1 },
            },
          }) + "\n",
        encoding: "utf8",
        timeout: 30000,
      },
    );
    assert.ok(JSON.parse(rejected).error);
    const altered = structuredClone(manifest);
    altered.evidence.head_sha = before;
    const alteredPath = path.join(root, "Altered");
    fs.mkdirSync(alteredPath);
    fs.writeFileSync(
      path.join(alteredPath, "Manifest.json"),
      JSON.stringify(altered),
    );
    assert.throws(() => validate("Altered", receipt, summary.sha256));
    assert.ok(
      crypto
        .createHash("sha256")
        .update(fs.readFileSync(path.join(root, "Bundle/Manifest.json")))
        .digest("hex") === summary.sha256,
    );
    process.stdout.write(
      "complete bundle process passed: 87 changed files, large unicode source, binary bytes, rename/delete, full reads, missing ranges, traversal, tampering and corrupt cache rebuild\n",
    );
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
}

exports.RunBundle = RunBundle;

if (require.main === module)
  RunBundle().catch((error) => {
    console.error(error);
    process.exitCode = 1;
  });
