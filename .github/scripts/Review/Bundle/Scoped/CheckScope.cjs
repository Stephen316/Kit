const fs = require("node:fs");
const crypto = require("node:crypto");
const hash = (value) => crypto.createHash("sha256").update(value).digest("hex");
const manifestBytes = fs.readFileSync("ReviewInput/Bundle/Manifest.json");
const manifest = JSON.parse(manifestBytes);
const context = JSON.parse(fs.readFileSync("ReviewInput/Context.json"));
const proof = JSON.parse(fs.readFileSync("ReviewInput/ScopeProof.json"));
if (
  (context.input_complete &&
    (!manifest.scoped_policy.complete ||
      !manifest.review_scope.budget.can_run ||
      fs.readFileSync("ReviewInput/Prompt.txt").length >
        manifest.review_scope.budget.prompt_limit_bytes ||
      !manifest.scoped_inputs.complete ||
      !manifest.scoped_references.complete ||
      manifest.review_scope.material_excluded.length ||
      manifest.review_scope.unavailable_diffs.length ||
      context.evidence.base_sha !== context.evidence.merge_base_sha ||
      manifest.generated_unverified.length ||
      manifest.required.some((id) =>
        manifest.entries.some((entry) => entry.id === id && entry.unavailable),
      ) ||
      (!manifest.review_scope?.selected_files &&
        !manifest.scoped_inputs.files.length) ||
      !manifest.review_scope?.generated_inputs_complete ||
      Buffer.byteLength(JSON.stringify(context.body || "")) > 20000)) ||
  hash(manifestBytes) !== process.argv[2] ||
  proof.manifest !== process.argv[2] ||
  manifest.review_scope?.mode !== "adaptive-diff" ||
  JSON.stringify(context.review_scope) !==
    JSON.stringify(manifest.review_scope) ||
  proof.scope_sha256 !== hash(JSON.stringify(manifest.review_scope)) ||
  proof.prompt_sha256 !== hash(fs.readFileSync("ReviewInput/Prompt.txt"))
)
  throw Error("Scoped review delivery evidence mismatch");
process.stdout.write(JSON.stringify({ complete: true, mode: "adaptive-diff" }));
