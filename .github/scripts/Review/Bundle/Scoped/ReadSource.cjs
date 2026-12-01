const path = require("node:path");
const zlib = require("node:zlib");
const crypto = require("node:crypto");
const { ReadFile } = require("../BundlePath.cjs");

function ReadSource(manifest, root, revision, name, maximum) {
  const entry = manifest.entries.find(
    (item) => item.revision === revision && item.path === name,
  );
  const metadata = entry && manifest.blobs[entry.oid];
  if (
    !entry ||
    entry.type !== "blob" ||
    !["100644", "100755"].includes(entry.mode) ||
    entry.unavailable ||
    !metadata?.text ||
    metadata.bytes > maximum
  )
    return null;
  const bytes = zlib.gunzipSync(ReadFile(path.join(root, "blobs", entry.oid)), {
    maxOutputLength: 134217728,
  });
  if (
    bytes.length !== metadata.bytes ||
    crypto.createHash("sha256").update(bytes).digest("hex") !== metadata.sha256
  )
    throw Error("Scoped source integrity mismatch");
  return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(
    bytes,
  );
}

module.exports = { ReadSource };
