const fs = require("node:fs");
const crypto = require("node:crypto");

function WriteScope(context, digest, prompt, instructions) {
  const scope = context.review_scope;
  const hash = (value) =>
    crypto.createHash("sha256").update(value).digest("hex");
  fs.mkdirSync("ReviewCoverage", { mode: 0o700 });
  fs.writeFileSync(
    "ReviewCoverage/Reads.jsonl",
    JSON.stringify({ manifest: digest }) + "\n",
    { flag: "wx", mode: 0o600 },
  );
  fs.writeFileSync("ReviewInput/Prompt.txt", prompt, {
    flag: "wx",
    mode: 0o600,
  });
  fs.writeFileSync(
    "ReviewInput/ScopeProof.json",
    JSON.stringify({
      manifest: digest,
      scope_sha256: hash(JSON.stringify(scope)),
      prompt_sha256: hash(prompt),
    }),
    { flag: "wx", mode: 0o400 },
  );
  fs.mkdirSync("ReviewUsage", { mode: 0o700 });
  fs.writeFileSync(
    "ReviewUsage/Usage.json",
    JSON.stringify({
      run_id: process.env.GITHUB_RUN_ID || "0",
      run_attempt: process.env.GITHUB_RUN_ATTEMPT || "1",
      policy_prefix_sha256: hash(instructions),
      inline_policy_bytes: 0,
      source_omissions_added: 0,
      review_budget_cents: context.review_runtime.budget_cents,
      review_target_cents: context.review_runtime.target_cents,
      status: "ready",
      attempts: [],
      budget_plan: scope.budget,
      review_scope: {
        mode: scope.mode,
        selected_files: scope.selected_files,
        outside_scope_files: scope.outside_scope_files,
        prompt_bytes: Buffer.byteLength(prompt),
      },
    }),
    { flag: "wx", mode: 0o600 },
  );
}

module.exports = { WriteScope };
