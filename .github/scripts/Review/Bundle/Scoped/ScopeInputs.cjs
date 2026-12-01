const { ReadSource } = require("./ReadSource.cjs");

function ScopeInputs(manifest, request, root) {
  const files = [];
  const missing = [];
  let used = 0;
  for (const name of request.GeneratedProof?.reviewed_inputs || []) {
    const file = request.FileList.find((item) => item.filename === name);
    if (!file)
      throw Error("Required planning input is outside the changed inventory");
    const entry = {
      path: name,
      before:
        file.status === "added"
          ? null
          : ReadSource(
              manifest,
              root,
              request.Evidence.merge_base_sha,
              file.previous_filename || name,
              512000 - used,
            ),
      after:
        file.status === "removed"
          ? null
          : ReadSource(
              manifest,
              root,
              request.Evidence.head_sha,
              name,
              512000 - used,
            ),
    };
    const size = Buffer.byteLength(JSON.stringify(entry));
    if (
      (entry.before === null && file.status !== "added") ||
      (entry.after === null && file.status !== "removed") ||
      size > 512000 - used
    ) {
      missing.push(name);
      continue;
    }
    files.push(entry);
    used += size;
  }
  return {
    complete: !missing.length,
    limit_bytes: 512000,
    selected_bytes: used,
    missing,
    files,
  };
}

module.exports = { ScopeInputs };
