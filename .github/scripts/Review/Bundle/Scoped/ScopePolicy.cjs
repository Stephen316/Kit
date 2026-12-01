const path = require("node:path");
const zlib = require("node:zlib");
const crypto = require("node:crypto");
const { ReadFile } = require("../BundlePath.cjs");

function ScopePolicy(manifest, policies, root) {
  let content = "Trusted repository policy snapshots follow:\n";
  const omitted = [];
  for (const policy of policies) {
    const entry = manifest.entries.find((item) => item.id === policy.id);
    if (
      !entry ||
      entry.path !== policy.path ||
      !manifest.required.includes(policy.id)
    )
      throw Error("Scoped policy identity mismatch");
    const metadata = manifest.blobs[entry.oid];
    if (
      entry.unavailable ||
      !metadata?.text ||
      Buffer.byteLength(content) + metadata.bytes + policy.path.length + 50 >
        200000
    ) {
      omitted.push(policy.path);
      continue;
    }
    const bytes = zlib.gunzipSync(
      ReadFile(path.join(root, "blobs", entry.oid)),
      { maxOutputLength: 134217728 },
    );
    if (
      bytes.length !== metadata.bytes ||
      crypto.createHash("sha256").update(bytes).digest("hex") !==
        metadata.sha256
    )
      throw Error("Scoped policy integrity mismatch");
    content += `\nPolicy: ${policy.path}\n${new TextDecoder("utf-8", { fatal: true }).decode(bytes)}\n`;
  }
  return { complete: omitted.length === 0, omitted, content };
}

module.exports = { ScopePolicy };
