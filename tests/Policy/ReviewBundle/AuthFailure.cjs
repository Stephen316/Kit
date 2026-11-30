const assert = require("node:assert/strict");
const http = require("node:http");
const { spawn } = require("node:child_process");

exports.AuthFailure = async function (args) {
  let requests = 0;
  let responses = 0;
  const server = http.createServer((request, response) => {
    if (request.method !== "POST" || request.url !== "/v1/responses") {
      response.writeHead(404);
      response.end();
      return;
    }
    requests++;
    request.resume();
    response.on("finish", () => responses++);
    response.writeHead(401, { "Content-Type": "application/json" });
    response.end(
      JSON.stringify({
        error: {
          message: "fixture authentication rejected",
          type: "authentication_error",
          code: "invalid_api_key",
        },
      }),
    );
  });
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, args[0] === "docker" ? "0.0.0.0" : "127.0.0.1", resolve);
  });
  try {
    const command = [...args];
    if (command[0] === "docker")
      command.splice(2, 0, "--add-host", "host.docker.internal:host-gateway");
    command.splice(
      command.length - 1,
      0,
      "-c",
      'model_provider="auth_fixture"',
      "-c",
      'model_providers.auth_fixture.name="auth fixture"',
      "-c",
      `model_providers.auth_fixture.base_url="http://${command[0] === "docker" ? "host.docker.internal" : "127.0.0.1"}:${server.address().port}/v1"`,
      "-c",
      'model_providers.auth_fixture.wire_api="responses"',
      "-c",
      "model_providers.auth_fixture.request_max_retries=0",
      "-c",
      "model_providers.auth_fixture.stream_max_retries=0",
    );
    const bootstrap = await new Promise((resolve, reject) => {
      const child = spawn(command[0], command.slice(1), { timeout: 45000 });
      let stdout = "";
      let stderr = "";
      child.stdout.on("data", (chunk) => {
        stdout += chunk;
      });
      child.stderr.on("data", (chunk) => {
        stderr += chunk;
      });
      child.on("error", reject);
      child.on("close", (status, signal) =>
        resolve({ status, signal, stdout, stderr }),
      );
      child.stdin.end(
        "Do not execute tools or produce a review; this unauthenticated transport probe must fail authentication.\n",
      );
    });
    assert.equal(
      bootstrap.signal,
      null,
      "authentication probe timed out or was killed",
    );
    assert.notEqual(bootstrap.status, 0);
    assert.ok(
      requests > 0,
      "real CLI did not reach the HTTP authentication fixture",
    );
    assert.equal(
      responses,
      requests,
      "fixture did not finish its HTTP 401 responses",
    );
    assert.match(bootstrap.stdout + bootstrap.stderr, /401/);
    assert.match(
      bootstrap.stdout + bootstrap.stderr,
      /fixture authentication rejected/,
    );
    assert.doesNotMatch(
      bootstrap.stdout,
      /"type":"(?:agent_message|command_execution|mcp_tool_call)"/,
    );
    return bootstrap;
  } finally {
    server.closeAllConnections();
    await new Promise((resolve) => server.close(resolve));
  }
};
