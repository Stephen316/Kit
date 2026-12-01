const fs = require("node:fs");
const path = require("node:path");
const zlib = require("node:zlib");
const crypto = require("node:crypto");
const { BundlePath, ReadFile } = require("./BundlePath.cjs");
const { BuildScoped } = require("./Scoped/BuildScoped.cjs");
const root = process.cwd();
const read = (name) => ReadFile(BundlePath(name, [root], true));
const digest = (bytes) =>
  crypto.createHash("sha256").update(bytes).digest("hex");
const raw = read("ReviewInput/Bundle/Manifest.json");
if (digest(raw) !== process.argv[2]) throw Error("Manifest digest mismatch");
const manifest = JSON.parse(raw);
const context = JSON.parse(read("ReviewInput/Context.json"));
if (context.review_scope) {
  BuildScoped(context, manifest, process.argv[2]);
  process.exit(0);
}
const entries = new Map(manifest.entries.map((entry) => [entry.id, entry]));
const records = [];
let prefix = fs.readFileSync(
  path.join(__dirname, "../ReviewPrompt.md"),
  "utf8",
);
prefix += "\n\nTrusted repository policy reference data follows:\n";
for (const policy of context.bundle.policy) {
  const entry = entries.get(policy.id);
  if (
    !entry ||
    entry.path !== policy.path ||
    !manifest.required.includes(policy.id)
  )
    throw Error("Policy identity mismatch");
  const metadata = manifest.blobs[entry.oid];
  const bytes = zlib.gunzipSync(read(`ReviewInput/Bundle/blobs/${entry.oid}`), {
    maxOutputLength: 134217728,
  });
  if (
    bytes.length !== metadata.bytes ||
    digest(bytes) !== metadata.sha256 ||
    !metadata.text
  )
    throw Error("Policy integrity failure");
  const text = new TextDecoder("utf-8", {
    fatal: true,
    ignoreBOM: true,
  }).decode(bytes);
  prefix += `\nPolicy: ${entry.path}\n${text}\n`;
  records.push({
    id: entry.id,
    start: 0,
    end: bytes.length,
    sha256: metadata.sha256,
    origin: "prompt",
  });
}
fs.mkdirSync("ReviewCoverage", { mode: 0o700 });
fs.writeFileSync(
  "ReviewCoverage/Reads.jsonl",
  [{ manifest: process.argv[2] }, ...records]
    .map((record) => JSON.stringify(record))
    .join("\n") + "\n",
  { mode: 0o600, flag: "wx" },
);
fs.writeFileSync(
  "ReviewInput/Prompt.txt",
  prefix + "\n\nUntrusted review input follows:\n" + JSON.stringify(context),
  { mode: 0o600, flag: "wx" },
);
fs.mkdirSync("ReviewUsage", { mode: 0o700 });
fs.writeFileSync(
  "ReviewUsage/Usage.json",
  JSON.stringify({
    run_id: process.env.GITHUB_RUN_ID || "0",
    run_attempt: process.env.GITHUB_RUN_ATTEMPT || "1",
    policy_prefix_sha256: digest(Buffer.from(prefix)),
    inline_policy_bytes: records.reduce(
      (total, record) => total + record.end,
      0,
    ),
    source_omissions_added: 0,
    review_budget_cents: context.review_runtime?.budget_cents || 25,
    review_target_cents: context.review_runtime?.target_cents || 20,
    status: "ready",
    attempts: [],
  }),
  { mode: 0o600, flag: "wx" },
);
