const { isUtf8 } = require("node:buffer");

function ScopeEntry(file, patch, allowance, remaining) {
  if (!isUtf8(patch)) return null;
  let end = Math.min(patch.length, allowance);
  while (end && end < patch.length && (patch[end] & 0xc0) === 0x80) end--;
  if (end < patch.length) end = Math.max(0, patch.lastIndexOf(10, end - 1) + 1);
  const entry = {
    path: file.filename,
    status: file.status,
    risk: file.risk,
    patch: "",
    patch_bytes: patch.length,
    assessed_bytes: end,
    truncated: end < patch.length,
  };
  while (true) {
    entry.patch = new TextDecoder("utf-8", { fatal: true }).decode(
      patch.subarray(0, end),
    );
    entry.assessed_bytes = end;
    entry.truncated = end < patch.length;
    if (!end || Buffer.byteLength(JSON.stringify(entry)) <= remaining) break;
    end = Math.max(0, patch.lastIndexOf(10, Math.floor(end * 0.75) - 1) + 1);
  }
  if (!end || !/^@@[^\n]*\n[\s\S]*?(?:^\+(?!\+)|^-(?!--))/m.test(entry.patch))
    return null;
  return entry;
}

module.exports = { ScopeEntry };
