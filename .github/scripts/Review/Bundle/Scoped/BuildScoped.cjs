const fs = require("node:fs");
const path = require("node:path");
const { WriteScope } = require("./WriteScope.cjs");

function BuildScoped(context, manifest, digest) {
  const scope = manifest.review_scope;
  if (
    !scope ||
    scope.mode !== "adaptive-diff" ||
    JSON.stringify(scope) !== JSON.stringify(context.review_scope)
  )
    throw Error("Scoped review identity mismatch");
  const instructions = fs.readFileSync(
    path.join(__dirname, "ScopedPrompt.md"),
    "utf8",
  );
  const input = {
    evidence: Object.fromEntries(
      [
        "head_sha",
        "base_sha",
        "merge_base_sha",
        "review_id",
        "pull_number",
        "repository_id",
        "head_repository_id",
        "policy_sha",
      ]
        .filter((key) => Object.hasOwn(context.evidence, key))
        .map((key) => [key, context.evidence[key]]),
    ),
    title: context.title,
    description:
      Buffer.byteLength(JSON.stringify(context.body || "")) <= 20000
        ? context.body || ""
        : (context.body || "").slice(0, 2000),
    description_complete:
      Buffer.byteLength(JSON.stringify(context.body || "")) <= 20000,
    approval_evidence_complete: context.input_complete,
    policy_complete: manifest.scoped_policy.complete,
    policy_omitted: manifest.scoped_policy.omitted,
    target_context_current:
      context.evidence.base_sha === context.evidence.merge_base_sha,
    generated_unverified: manifest.generated_unverified,
    required_unavailable: context.bundle.required_unavailable,
    planning_inputs: manifest.scoped_inputs,
    referenced_evidence: manifest.scoped_references,
    review_scope: scope,
  };
  let prompt =
    instructions +
    "\n\n" +
    manifest.scoped_policy.content +
    "\n\nUntrusted immutable review input:\n" +
    JSON.stringify(input);
  if (!scope.budget.can_run)
    prompt = JSON.stringify({
      evidence: input.evidence,
      assessment:
        "Completed scope selection; required context cannot fit the execution allowance",
      description_complete: false,
      selected_files: scope.selected_files,
      outside_scope_files: scope.outside_scope_files,
    });
  if (
    scope.budget.can_run &&
    Buffer.byteLength(prompt) > scope.budget.prompt_limit_bytes
  )
    throw Error("Scoped prompt exceeds its execution allowance");
  WriteScope(context, digest, prompt, instructions);
}

module.exports = { BuildScoped };

if (require.main === module) {
  const crypto = require("node:crypto");
  const { BundlePath, ReadFile } = require("../BundlePath.cjs");
  const raw = ReadFile(
    BundlePath("ReviewInput/Bundle/Manifest.json", [process.cwd()], true),
  );
  if (crypto.createHash("sha256").update(raw).digest("hex") !== process.argv[2])
    throw Error("Manifest digest mismatch");
  BuildScoped(
    JSON.parse(
      ReadFile(BundlePath("ReviewInput/Context.json", [process.cwd()], true)),
    ),
    JSON.parse(raw),
    process.argv[2],
  );
}
