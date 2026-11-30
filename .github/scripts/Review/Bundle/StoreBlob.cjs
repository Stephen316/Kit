const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const zlib = require("node:zlib");
const { execFileSync } = require("node:child_process");
const { ReadFile } = require("./BundlePath.cjs");

function StoreBlob(oid, root, cache) {
  if (!/^[a-f0-9]{40}$/.test(oid)) throw Error("Invalid Git blob identity");
  const cached = path.join(cache, oid);
  let bytes;
  try {
    bytes = zlib.gunzipSync(ReadFile(cached, 135266304), {
      maxOutputLength: 134217728,
    });
    if (
      crypto
        .createHash("sha1")
        .update(`blob ${bytes.length}\0`)
        .update(bytes)
        .digest("hex") !== oid
    )
      bytes = undefined;
  } catch {
    bytes = undefined;
  }
  if (!bytes) {
    bytes = execFileSync("git", ["cat-file", "blob", oid], {
      maxBuffer: 134217728,
      timeout: 30000,
    });
    if (
      crypto
        .createHash("sha1")
        .update(`blob ${bytes.length}\0`)
        .update(bytes)
        .digest("hex") !== oid
    )
      throw Error("Git blob integrity failure");
    const temporary = path.join(cache, `${oid}.${process.pid}.tmp`);
    fs.writeFileSync(temporary, zlib.gzipSync(bytes), {
      flag: "wx",
      mode: 0o400,
    });
    fs.renameSync(temporary, cached);
  }
  fs.writeFileSync(path.join(root, "blobs", oid), zlib.gzipSync(bytes), {
    flag: "wx",
    mode: 0o400,
  });
  let text = !bytes.includes(0);
  try {
    new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    text = false;
  }
  return {
    bytes: bytes.length,
    sha256: crypto.createHash("sha256").update(bytes).digest("hex"),
    text,
  };
}

module.exports = { StoreBlob };
