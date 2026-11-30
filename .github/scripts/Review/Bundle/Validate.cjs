const crypto = require("node:crypto");
const { BundlePath, ReadFile } = require("./BundlePath.cjs");
const [manifestPath, receiptPath, expectedDigest] = process.argv.slice(2);
const raw = ReadFile(BundlePath(manifestPath, [process.cwd()], true));
if (
  !/^[a-f0-9]{64}$/.test(expectedDigest) ||
  crypto.createHash("sha256").update(raw).digest("hex") !== expectedDigest
)
  throw Error("Manifest digest mismatch");
const manifest = JSON.parse(raw);
if (
  !Array.isArray(manifest.generated_unverified) ||
  manifest.generated_unverified.length
)
  throw Error("Required generated reconstruction is incomplete");
const required = manifest.required;
if (!Array.isArray(required) || new Set(required).size !== required.length)
  throw Error("Invalid required inventory");
const entries = new Map(manifest.entries.map((entry) => [entry.id, entry]));
if (entries.size !== manifest.entries.length)
  throw Error("Duplicate source identity");
const lines = ReadFile(BundlePath(receiptPath, [process.cwd()], true))
  .toString("utf8")
  .split("\n");
if (lines.pop() !== "") throw Error("Incomplete coverage receipt");
const header = JSON.parse(lines.shift());
if (header.manifest !== expectedDigest)
  throw Error("Coverage manifest mismatch");
const ranges = new Map();
for (const line of lines) {
  const record = JSON.parse(line);
  if (
    Object.keys(record).length === 1 &&
    (record.event === "initialize" || record.event === "tools/list")
  )
    continue;
  const entry = entries.get(record.id);
  if (!entry || entry.type !== "blob") throw Error("Unknown coverage source");
  const info = manifest.blobs[entry.oid];
  if (
    !info ||
    record.sha256 !== info.sha256 ||
    !Number.isSafeInteger(record.start) ||
    !Number.isSafeInteger(record.end) ||
    record.start < 0 ||
    record.end < record.start ||
    record.end > info.bytes ||
    (record.start === record.end && info.bytes !== 0)
  )
    throw Error("Invalid coverage range");
  if (!ranges.has(entry.oid)) ranges.set(entry.oid, []);
  ranges.get(entry.oid).push([record.start, record.end]);
}
for (const id of required) {
  const entry = entries.get(id);
  if (
    !entry ||
    entry.type !== "blob" ||
    !manifest.blobs[entry.oid] ||
    manifest.blobs[entry.oid].unavailable
  )
    throw Error("Required source missing");
  const info = manifest.blobs[entry.oid];
  const reads = (ranges.get(entry.oid) || []).sort((a, b) => a[0] - b[0]);
  if (!reads.length) throw Error(`Missing source coverage: ${id}`);
  let end = 0;
  for (const [start, finish] of reads) {
    if (start > end) throw Error(`Missing source range: ${id}`);
    end = Math.max(end, finish);
  }
  if (end !== info.bytes) throw Error(`Incomplete source coverage: ${id}`);
}
process.stdout.write(
  JSON.stringify({
    manifest: expectedDigest,
    required: required.length,
    complete: true,
  }),
);
