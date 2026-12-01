const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const zlib = require("node:zlib");
const { execFileSync, spawn } = require("node:child_process");

module.exports = async function (
  root,
  scripts,
  summary,
  catalog,
  codexMode,
  scenario = "complete",
) {
  const manifest = JSON.parse(
    fs.readFileSync(path.join(root, "DirectBundle/Manifest.json")),
  );
  const entries = new Map(manifest.entries.map((entry) => [entry.id, entry]));
  const required = [
    ...new Map(
      manifest.required.map((id) => [entries.get(id).oid, id]),
    ).values(),
  ];
  if (codexMode === "container")
    fs.mkdirSync(path.join(root, "ReviewCoverage"));
  if (codexMode === "container") fs.mkdirSync(path.join(root, "ReviewAuth"));
  const receipt = path.join(
    root,
    codexMode === "container"
      ? "ReviewCoverage/Reads.jsonl"
      : "DirectReads.jsonl",
  );
  let index = 0;
  let offset = 0;
  let count = 0;
  let pending = false;
  let failure;
  let firstVerdict = false;
  let resumed = false;
  let missing;
  const server = http.createServer((request, response) => {
    const chunks = [];
    request.on("data", (chunk) => chunks.push(chunk));
    request.on("end", () => {
      try {
        const body = JSON.parse(Buffer.concat(chunks));
        const inputs = body.input;
        if (pending) {
          const output = inputs
            .filter((item) => item.type === "function_call_output")
            .at(-1);
          assert.ok(output);
          const text = output.output.map((item) => item.text || "").join("\n");
          const page = JSON.parse(text.slice(text.indexOf("{")));
          const entry = entries.get(required[index]);
          const source = zlib.gunzipSync(
            fs.readFileSync(path.join(root, "DirectBundle/blobs", entry.oid)),
          );
          assert.equal(page.id, required[index]);
          assert.equal(page.start, offset);
          assert.deepEqual(
            page.encoding === "utf8"
              ? Buffer.from(page.text, "utf8")
              : Buffer.from(page.content, "base64"),
            source.subarray(page.start, page.end),
          );
          assert.equal(
            page.text,
            manifest.blobs[entry.oid].text
              ? source.subarray(page.start, page.end).toString("utf8")
              : undefined,
          );
          if (page.next === null) {
            index++;
            offset = 0;
          } else offset = page.next;
          pending = false;
        }
        if (codexMode === "container" && firstVerdict && !resumed) {
          const coverage = JSON.parse(
            execFileSync(
              "node",
              [
                path.join(scripts, "Validate.cjs"),
                path.join(root, "DirectBundle/Manifest.json"),
                receipt,
                summary.sha256,
                "--missing",
              ],
              { cwd: root, encoding: "utf8" },
            ),
          );
          assert.equal(coverage.complete, false);
          missing = coverage.missing;
          assert.ok(missing.length);
          resumed = true;
        }
        if (resumed && !firstVerdict)
          throw new Error("resume preceded first verdict");
        if (resumed && missing) {
          const context = JSON.stringify(inputs);
          assert.match(context, /fixture-first-incomplete/);
          for (const range of missing) {
            assert.ok(context.includes(range.id));
            assert.ok(context.includes(`\\"start\\":${range.start}`));
            assert.ok(context.includes(`\\"end\\":${range.end}`));
          }
          missing = null;
        }
        let item;
        if (count++ === 0) {
          assert.doesNotMatch(
            JSON.stringify(body.tools || []),
            /code_mode|execute/i,
          );
          item = {
            id: "ts_0",
            type: "tool_search_call",
            call_id: "search_0",
            execution: "client",
            arguments: { query: "code mode execute", limit: 10 },
            status: "completed",
          };
        } else if (count === 2) {
          const search = inputs
            .filter((item) => item.type === "tool_search_output")
            .at(-1);
          assert.ok(search);
          assert.doesNotMatch(
            JSON.stringify(search.tools),
            /code_mode|execute/i,
          );
          assert.throws(() =>
            execFileSync(
              "node",
              [
                path.join(scripts, "Validate.cjs"),
                path.join(root, "DirectBundle/Manifest.json"),
                receipt,
                summary.sha256,
              ],
              { cwd: root, stdio: "pipe" },
            ),
          );
          item = {
            id: "ts_1",
            type: "tool_search_call",
            call_id: "search_1",
            execution: "client",
            arguments: { query: "review_source read", limit: 1 },
            status: "completed",
          };
        } else if (!firstVerdict && count > 3) {
          firstVerdict = true;
          item = {
            id: "msg_first",
            type: "message",
            role: "assistant",
            status: "completed",
            content: [
              {
                type: "output_text",
                text: '{"complete":false,"reason":"fixture-first-incomplete"}',
                annotations: [],
              },
            ],
          };
        } else if (resumed && scenario === "exhausted") {
          item = {
            id: `msg_exhausted_${count}`,
            type: "message",
            role: "assistant",
            status: "completed",
            content: [
              {
                type: "output_text",
                text: '{"complete":false,"reason":"unread sources"}',
                annotations: [],
              },
            ],
          };
        } else if (index < required.length) {
          item = {
            id: `fc_${count}`,
            type: "function_call",
            call_id: `call_${count}`,
            name: "read",
            namespace: "mcp__review_source",
            arguments: JSON.stringify({
              id: required[index],
              start: offset,
              length: 65536,
            }),
            status: "completed",
          };
          pending = true;
        } else
          item = {
            id: "msg_1",
            type: "message",
            role: "assistant",
            status: "completed",
            content: [
              {
                type: "output_text",
                text:
                  scenario === "incomplete"
                    ? '{"complete":false,"reason":"unavailable caller"}'
                    : '{"complete":true,"reason":"verified"}',
                annotations: [],
              },
            ],
          };
        const result = {
          id: `resp_${count}`,
          object: "response",
          status: "completed",
          output: [item],
          usage: { input_tokens: 100, output_tokens: 10, total_tokens: 110 },
        };
        response.writeHead(200, { "Content-Type": "text/event-stream" });
        for (const event of [
          {
            type: "response.created",
            response: { ...result, status: "in_progress", output: [] },
          },
          { type: "response.output_item.added", output_index: 0, item },
          { type: "response.output_item.done", output_index: 0, item },
          { type: "response.completed", response: result },
        ])
          response.write(`data: ${JSON.stringify(event)}\n\n`);
        response.end();
      } catch (error) {
        failure = error;
        response.writeHead(500);
        response.end();
      }
    });
  });
  await new Promise((resolve) =>
    server.listen(
      0,
      codexMode === "container" ? "0.0.0.0" : "127.0.0.1",
      resolve,
    ),
  );
  try {
    const args = [
      "exec",
      "--model",
      "gpt-6.1-terra",
      "--ignore-user-config",
      "--ignore-rules",
      "--skip-git-repo-check",
      "--sandbox",
      "read-only",
      "--json",
      "--disable",
      "code_mode",
      "--disable",
      "code_mode_host",
      "--disable",
      "shell_tool",
      "--disable",
      "unified_exec",
      "--disable",
      "apps",
      "--disable",
      "plugins",
      "--disable",
      "browser_use",
      "--disable",
      "computer_use",
      "--disable",
      "multi_agent",
      "--disable",
      "multi_agent_v2",
      "--disable",
      "view_image",
      "--disable",
      "image_generation",
      "--disable",
      "skill_search",
      "--disable",
      "tool_suggest",
      "--disable",
      "goals",
      "--disable",
      "artifact",
      "--disable",
      "sleep_tool",
      "--disable",
      "hooks",
      "-c",
      'web_search="disabled"',
      "-c",
      "tool_output_token_limit=131072",
      "-c",
      `model_catalog_json=${JSON.stringify(catalog)}`,
      "-c",
      'model_provider="fixture"',
      "-c",
      'model_providers.fixture.name="fixture"',
      "-c",
      `model_providers.fixture.base_url="http://${codexMode === "container" ? "host.docker.internal" : "127.0.0.1"}:${server.address().port}/v1"`,
      "-c",
      'model_providers.fixture.wire_api="responses"',
      "-c",
      'mcp_servers.review_source.command="node"',
      "-c",
      `mcp_servers.review_source.args=${JSON.stringify([path.join(scripts, "Reader.cjs"), path.join(root, "DirectBundle"), receipt, summary.sha256])}`,
      "-c",
      "mcp_servers.review_source.required=true",
      "-c",
      'mcp_servers.review_source.enabled_tools=["inventory","read","search","references"]',
      "Read every source",
    ];
    let command;
    if (codexMode === "copied") {
      command = process.execPath;
      args.unshift(path.join(root, "Codex/bin/codex.js"));
    } else if (codexMode === "installed") command = "codex";
    else if (codexMode === "local") command = "/Users/jdharc/.local/bin/codex";
    else if (codexMode === "container") {
      command = "docker";
      for (let i = 0; i < args.length; i++) {
        args[i] = args[i]
          .replaceAll(
            path.join(scripts, "Reader.cjs"),
            "/opt/kit-review/Reader.cjs",
          )
          .replaceAll(path.join(root, "DirectBundle"), "/sources")
          .replaceAll(receipt, "/coverage/Reads.jsonl")
          .replaceAll(catalog, "/opt/kit-review/Models.json");
      }
      fs.mkdirSync(path.join(root, "ReviewOutput"));
      fs.mkdirSync(path.join(root, "ReviewInput"));
      fs.cpSync(
        path.join(root, "DirectBundle"),
        path.join(root, "ReviewInput/Bundle"),
        { recursive: true },
      );
      fs.mkdirSync(path.join(root, ".github/scripts/Review"), {
        recursive: true,
      });
      fs.cpSync(scripts, path.join(root, ".github/scripts/Review/Bundle"), {
        recursive: true,
      });
      args.splice(
        args.length - 1,
        1,
        "--output-last-message",
        "/output/Report.json",
        "-",
      );
      args.unshift(
        "run",
        "--rm",
        "--name",
        `kit-review-fixture-${process.pid}-${scenario}`,
        "--interactive",
        "--add-host=host.docker.internal:host-gateway",
        "--read-only",
        "--user",
        `${process.getuid()}:${process.getgid()}`,
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=128",
        "--memory=4g",
        "--cpus=2",
        "--tmpfs",
        `/run/kit-review:rw,noexec,nosuid,size=256m,mode=0700,uid=${process.getuid()},gid=${process.getgid()}`,
        "--mount",
        `type=bind,src=${path.join(root, "DirectBundle")},dst=/sources,readonly`,
        "--mount",
        `type=bind,src=${path.join(root, "ReviewCoverage")},dst=/coverage`,
        "--mount",
        `type=bind,src=${path.join(root, "ReviewAuth")},dst=/auth`,
        "--mount",
        `type=bind,src=${path.join(root, "ReviewOutput")},dst=/output`,
        "--env",
        "CODEX_HOME=/auth",
        "--env",
        "HOME=/run/kit-review",
        "--env",
        "TMPDIR=/run/kit-review",
        "--workdir",
        "/run/kit-review",
        "kit-review-runtime",
        "codex",
      );
    } else throw new Error("unsupported codex mode");
    const run = (arguments_) =>
      new Promise((resolve, reject) => {
        const child = spawn(command, arguments_, {
          cwd: root,
          env: { ...process.env, CODEX_HOME: path.join(root, "DirectAuth") },
        });
        child.stdin.end();
        let stderr = "";
        let stdout = "";
        child.stderr.on("data", (chunk) => {
          stderr += chunk;
        });
        child.stdout.on("data", (chunk) => {
          stdout += chunk;
        });
        child.on("error", reject);
        child.on("close", (status) => {
          if (failure) return reject(failure);
          if (status !== 0) return reject(new Error(stderr));
          resolve(
            stdout
              .split("\n")
              .filter(Boolean)
              .map((line) => JSON.parse(line)),
          );
        });
      });
    if (codexMode === "container") {
      const python = fs.existsSync(path.join(root, ".venv/bin/python"))
        ? path.join(root, ".venv/bin/python")
        : "python3";
      const code =
        "import json,os;import Runtime.RunTurns as r;from Runtime.RunProcess import RunProcess;r.ModelArguments=lambda _:json.loads(os.environ['FIXTURE_ARGS']);RunProcess({'bundle_sha256':os.environ['FIXTURE_DIGEST']},'Read every source',120)";
      await new Promise((resolve, reject) => {
        const child = spawn(python, ["-c", code], {
          cwd: root,
          env: {
            ...process.env,
            PYTHONPATH: path.dirname(scripts),
            FIXTURE_ARGS: JSON.stringify([command, ...args]),
            FIXTURE_DIGEST: summary.sha256,
          },
        });
        let stderr = "";
        child.stderr.on("data", (chunk) => {
          stderr += chunk;
        });
        child.on("error", reject);
        child.on("close", (status) => {
          if (failure) return reject(failure);
          if (status !== 0)
            return reject(
              new Error(
                `${scenario}: first=${firstVerdict} resumed=${resumed} count=${count}: ${stderr}`,
              ),
            );
          resolve();
        });
      });
      if (scenario === "exhausted") {
        assert.ok(index < required.length);
        assert.ok(count <= 7);
      } else assert.equal(index, required.length);
      assert.equal(
        JSON.parse(fs.readFileSync(path.join(root, "ReviewOutput/Report.json")))
          .complete,
        scenario === "complete",
      );
      assert.ok(resumed);
      const diagnosticText = fs.readFileSync(
        path.join(root, "ReviewOutput/Diagnostics.json"),
        "utf8",
      );
      const diagnostic = JSON.parse(diagnosticText);
      assert.equal(diagnostic.process, "success");
      assert.equal(diagnostic.report_available, true);
      assert.ok(diagnostic.events["thread.started"] >= 2);
      assert.ok(diagnostic.events.tool_calls > 0);
      assert.ok(!diagnosticText.includes("fixture-first-incomplete"));
      assert.ok(!diagnosticText.includes("thread_id"));
      const usage = JSON.parse(
        fs.readFileSync(path.join(root, "ReviewUsage/Usage.json")),
      );
      assert.ok(usage.attempts.length <= 2);
      assert.ok(usage.reported_input_tokens > 0);
      assert.ok(usage.reported_output_tokens > 0);
      assert.equal(usage.usage_source, "session_token_count");
      assert.ok(usage.attempts.every((attempt) => attempt.usage_complete));
      assert.ok(!JSON.stringify(usage).includes("fixture-first-incomplete"));
      assert.ok(!JSON.stringify(usage).includes("private account sentinel"));
      return receipt;
    }
    const events = await run(args);
    const started = events.filter((event) => event.type === "thread.started");
    assert.equal(started.length, 1);
    assert.match(started[0].thread_id, /^[0-9a-f-]{36}$/);
    assert.ok(firstVerdict);
    assert.ok(JSON.stringify(events).includes("fixture-first-incomplete"));
    const coverage = JSON.parse(
      execFileSync(
        "node",
        [
          path.join(scripts, "Validate.cjs"),
          path.join(root, "DirectBundle/Manifest.json"),
          receipt,
          summary.sha256,
          "--missing",
        ],
        { cwd: root, encoding: "utf8" },
      ),
    );
    assert.equal(coverage.complete, false);
    missing = coverage.missing;
    assert.ok(missing.length);
    resumed = true;
    const resumeArgs = args
      .slice(0, -1)
      .concat([
        "resume",
        started[0].thread_id,
        `Continue with exact unread ranges: ${JSON.stringify(missing)}`,
      ]);
    const resumedEvents = await run(resumeArgs);
    assert.equal(
      resumedEvents.find((event) => event.type === "thread.started").thread_id,
      started[0].thread_id,
    );
    assert.equal(index, required.length);
    assert.ok(count > 2);
    return receipt;
  } finally {
    server.close();
  }
};
