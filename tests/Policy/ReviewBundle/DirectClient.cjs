const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const zlib = require("node:zlib");
const { execFileSync, spawn } = require("node:child_process");

module.exports = async function (root, scripts, summary, catalog, codexMode) {
  const manifest = JSON.parse(
    fs.readFileSync(path.join(root, "DirectBundle/Manifest.json")),
  );
  const entries = new Map(manifest.entries.map((entry) => [entry.id, entry]));
  const required = [
    ...new Map(
      manifest.required.map((id) => [entries.get(id).oid, id]),
    ).values(),
  ];
  const receipt = path.join(root, "DirectReads.jsonl");
  let index = 0;
  let offset = 0;
  let count = 0;
  let pending = false;
  let failure;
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
            Buffer.from(page.content, "base64"),
            source.subarray(page.start, page.end),
          );
          assert.equal(
            page.text,
            manifest.blobs[entry.oid].text
              ? source.subarray(page.start, page.end).toString("utf8")
              : null,
          );
          if (page.next === null) {
            index++;
            offset = 0;
          } else offset = page.next;
          pending = false;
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
              length: 4096,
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
              { type: "output_text", text: "verified", annotations: [] },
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
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const args = [
      "exec",
      "--model",
      "gpt-6.1-terra",
      "--ignore-user-config",
      "--ignore-rules",
      "--skip-git-repo-check",
      "--ephemeral",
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
      `model_catalog_json=${JSON.stringify(catalog)}`,
      "-c",
      'model_provider="fixture"',
      "-c",
      'model_providers.fixture.name="fixture"',
      "-c",
      `model_providers.fixture.base_url="http://127.0.0.1:${server.address().port}/v1"`,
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
    else throw new Error("unsupported codex mode");
    const child = spawn(command, args, {
      cwd: root,
      env: { ...process.env, CODEX_HOME: path.join(root, "DirectAuth") },
    });
    child.stdin.end();
    let stderr = "";
    child.stderr.on("data", (chunk) => {
      stderr += chunk;
    });
    const status = await new Promise((resolve, reject) => {
      child.on("error", reject);
      child.on("close", resolve);
    });
    if (failure) throw failure;
    assert.equal(status, 0, stderr);
    assert.equal(index, required.length);
    assert.ok(count > 2);
    return receipt;
  } finally {
    server.close();
  }
};
