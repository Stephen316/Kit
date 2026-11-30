const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");

require("./RunBundle.cjs")
  .RunBundle(
    async ({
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
    }) => {
      for (const name of [
        "ReviewAuth",
        "ReviewOutput",
        "ReviewCoverage",
        "ReviewInput",
        ".github/scripts/Review",
      ])
        fs.mkdirSync(path.join(root, name), { recursive: true });
      fs.cpSync(
        path.join(root, "Bundle"),
        path.join(root, "ReviewInput/Bundle"),
        { recursive: true },
      );
      fs.writeFileSync(
        path.join(root, "ReviewAuth/auth.json"),
        "private account sentinel",
      );
      fs.writeFileSync(
        path.join(root, ".github/scripts/Review/ReviewSchema.json"),
        "{}",
      );
      const settings = JSON.parse(
        fs.readFileSync(registry, "utf8"),
      ).AccountReview;
      const runtime = {
        model: settings.Model,
        reasoning_effort: settings.ReasoningEffort,
        service_tier: settings.ServiceTier,
        bundle_sha256: summary.sha256,
      };
      const code =
        "import json,sys;from Runtime.ModelArguments import ModelArguments;print(json.dumps(ModelArguments(json.loads(sys.argv[1]))))";
      const args = JSON.parse(
        execFileSync(python, ["-c", code, JSON.stringify(runtime)], {
          cwd: root,
          encoding: "utf8",
          env: {
            ...process.env,
            PYTHONPATH: path.dirname(scripts),
            GITHUB_RUN_ID: String(Date.now()),
            GITHUB_RUN_ATTEMPT: "1",
          },
        }),
      );
      const prefix = args.slice(0, args.indexOf("kit-review-runtime") + 1);
      const request =
        JSON.stringify({
          jsonrpc: "2.0",
          id: 1,
          method: "tools/call",
          params: {
            name: "read",
            arguments: { id: large.id, start: 0, length: 100 },
          },
        }) + "\n";
      const result = execFileSync(
        prefix[0],
        [
          ...prefix.slice(1),
          "node",
          "/opt/kit-review/Reader.cjs",
          "/sources",
          "/coverage/Reads.jsonl",
          summary.sha256,
        ],
        { input: request, encoding: "utf8", timeout: 60000 },
      );
      assert.ok(JSON.parse(result).result.content[0].text.includes(large.id));
      assert.ok(!result.includes("private account sentinel"));
      assert.throws(() =>
        validate(
          "Bundle",
          path.join(root, "ReviewCoverage/Reads.jsonl"),
          summary.sha256,
        ),
      );
      const manifestFile = path.join(root, "ReviewInput/Bundle/Manifest.json");
      fs.renameSync(manifestFile, manifestFile + ".saved");
      fs.symlinkSync("Manifest.json.saved", manifestFile);
      try {
        assert.throws(() =>
          execFileSync(
            prefix[0],
            [
              ...prefix.slice(1),
              "node",
              "/opt/kit-review/Reader.cjs",
              "/sources",
              "/coverage/SymlinkReads.jsonl",
              summary.sha256,
            ],
            {
              input: request,
              encoding: "utf8",
              timeout: 60000,
              stdio: ["pipe", "pipe", "pipe"],
            },
          ),
        );
      } finally {
        fs.unlinkSync(manifestFile);
        fs.renameSync(manifestFile + ".saved", manifestFile);
      }
      const configuration = [];
      for (let index = 0; index < args.length - 1; index++)
        if (args[index] === "-c" && args[index + 1].startsWith("mcp_servers."))
          configuration.push("-c", args[index + 1]);
      const loaded = JSON.parse(
        execFileSync(
          prefix[0],
          [
            ...prefix.slice(1),
            "codex",
            ...configuration,
            "mcp",
            "get",
            "review_source",
            "--json",
          ],
          { encoding: "utf8", timeout: 60000 },
        ),
      );
      assert.equal(loaded.transport.command, "node");
      assert.ok(loaded.transport.args.includes(summary.sha256));
      fs.renameSync(
        path.join(root, "ReviewCoverage/Reads.jsonl"),
        path.join(root, "ReviewCoverage/ProbeReads.jsonl"),
      );
      fs.writeFileSync(
        path.join(root, "ReviewAuth/auth.json"),
        JSON.stringify({ OPENAI_API_KEY: "reviewer-process-test-not-real" }),
      );
      const bootstrap = await require("./AuthFailure.cjs").AuthFailure(args);
      assert.notEqual(bootstrap.status, 0);
      assert.ok(
        fs.existsSync(path.join(root, "ReviewCoverage/Reads.jsonl")),
        "actual codex startup did not launch the required source reader",
      );
      assert.match(
        bootstrap.stdout + bootstrap.stderr,
        /401|invalid.*key|authentication/i,
      );
      require("./CheckStartup.cjs").CheckStartup(
        fs.readFileSync(path.join(root, "ReviewCoverage/Reads.jsonl"), "utf8"),
        summary.sha256,
      );
      const report = path.join(root, "ReviewOutput/Report.json");
      assert.ok(
        !fs.existsSync(report) || fs.readFileSync(report).length === 0,
        "authentication failure produced review content",
      );
      assert.doesNotMatch(bootstrap.stderr, /Code Mode is unavailable/);
      const container = execFileSync(
        "docker",
        ["create", "kit-review-runtime"],
        { encoding: "utf8" },
      ).trim();
      try {
        if (!process.env.KIT_DIRECT_CODEX)
          execFileSync("docker", [
            "cp",
            `${container}:/usr/local/lib/node_modules/@openai/codex`,
            path.join(root, "Codex"),
          ]);
        execFileSync("docker", [
          "cp",
          `${container}:/opt/kit-review/Models.json`,
          path.join(root, "Models.json"),
        ]);
      } finally {
        execFileSync("docker", ["rm", container]);
      }
      const directRequest = JSON.parse(
        fs.readFileSync(path.join(root, "Request.json")),
      );
      directRequest.FileList = files.filter((file) =>
        ["Large.md", "Escaped.md", "Evidence.bin"].includes(file.filename),
      );
      write("Request.json", JSON.stringify(directRequest));
      const direct = collect("DirectBundle");
      for (const scenario of ["complete", "incomplete", "exhausted"]) {
        const scenarioRoot = fs.mkdtempSync(path.join(root, "Continuation-"));
        fs.cpSync(
          path.join(root, "DirectBundle"),
          path.join(scenarioRoot, "DirectBundle"),
          { recursive: true },
        );
        fs.mkdirSync(path.join(scenarioRoot, "DirectAuth"));
        const result = await require("./DirectClient.cjs")(
          scenarioRoot,
          scripts,
          direct,
          path.join(root, "Models.json"),
          "container",
          scenario,
        );
        if (scenario === "exhausted")
          assert.throws(() => validate("DirectBundle", result, direct.sha256));
        else
          assert.equal(
            JSON.parse(validate("DirectBundle", result, direct.sha256))
              .complete,
            true,
          );
      }
      directRequest.FileList = files;
      write("Request.json", JSON.stringify(directRequest));
    },
  )
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  });
