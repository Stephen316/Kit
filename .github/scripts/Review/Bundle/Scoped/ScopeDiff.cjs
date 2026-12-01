const { execFileSync } = require("node:child_process");
const { ScopeEntry } = require("./ScopeEntry.cjs");
const { MaterialPath } = require("./ScopeMaterial.cjs");

function ScopeDiff(request) {
  if (
    !Number.isSafeInteger(request.Settings.ReviewBudgetCents) ||
    request.Settings.ReviewBudgetCents < 1 ||
    request.Settings.ReviewBudgetCents > 10000
  )
    throw Error("Invalid scoped review allowance");
  const limit = Math.min(
    60000,
    Math.max(4000, request.Settings.ReviewBudgetCents * 300),
  );
  const ranked = request.FileList.map((file) => ({
    ...file,
    risk: (request.GeneratedProof?.reviewed_inputs || []).includes(
      file.filename,
    )
      ? 4
      : [file.filename, file.previous_filename].some(MaterialPath)
        ? 5
        : /auth|secret|token|security|permission|migration|workflow/i.test(
              file.filename,
            )
          ? 3
          : /\.(py|js|cjs|ts|tsx|yml|yaml)$/.test(file.filename)
            ? 2
            : 1,
  })).sort(
    (left, right) =>
      right.risk - left.risk || left.filename.localeCompare(right.filename),
  );
  const selected = [];
  const unavailable = [];
  let used = 0;
  let remaining = request.FileList.length;
  for (const file of ranked) {
    if (used >= limit || remaining === 0) break;
    if (Object.hasOwn(request.GeneratedProof?.files || {}, file.filename)) {
      remaining--;
      continue;
    }
    const patch = ReadPatch(request, file);
    if (patch === null) {
      unavailable.push(file.filename);
      remaining--;
      continue;
    }
    const entry = ScopeEntry(
      file,
      patch,
      Math.min(
        limit - used,
        Math.max(2000, Math.floor((limit - used) / remaining)),
      ),
      limit - used,
    );
    if (entry) {
      selected.push(entry);
      used += Buffer.byteLength(JSON.stringify(entry));
    }
    remaining--;
  }
  return {
    mode: "adaptive-diff",
    limit_bytes: limit,
    selected_bytes: used,
    changed_files: request.FileList.length,
    selected_files: selected.length,
    outside_scope_files: request.FileList.length - selected.length,
    unavailable_diffs: unavailable,
    files: selected,
  };
}

function ReadPatch(request, file) {
  try {
    return execFileSync(
      "git",
      [
        "--literal-pathspecs",
        "--no-pager",
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--no-color",
        "--unified=5",
        request.Evidence.merge_base_sha,
        request.Evidence.head_sha,
        "--",
        file.filename,
        ...(file.previous_filename ? [file.previous_filename] : []),
      ],
      { maxBuffer: 134217728, timeout: 30000 },
    );
  } catch (error) {
    if (error.code === "ENOBUFS") return null;
    throw error;
  }
}

module.exports = { ScopeDiff };
