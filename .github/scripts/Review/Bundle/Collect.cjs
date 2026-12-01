const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { execFileSync } = require("node:child_process");
const { StoreBlob } = require("./StoreBlob.cjs");
const { BundlePath, ReadFile } = require("./BundlePath.cjs");
const { ScopeDiff } = require("./Scoped/ScopeDiff.cjs");
const { ScopeReferences } = require("./Scoped/ScopeReferences.cjs");
const { ScopeInputs } = require("./Scoped/ScopeInputs.cjs");
const { ScopePolicy } = require("./Scoped/ScopePolicy.cjs");
const { ScopeBudget } = require("./Scoped/ScopeBudget.cjs");
const { ScopeMaterial } = require("./Scoped/ScopeMaterial.cjs");

const hash = (bytes) => crypto.createHash("sha256").update(bytes).digest("hex");
const [input, destination] = process.argv.slice(2);
const request = JSON.parse(
  ReadFile(BundlePath(input, [process.cwd()], true)).toString("utf8"),
);
const root = BundlePath(destination, [process.cwd()], false);
const cache = path.resolve("ReviewBlobCache");
fs.mkdirSync(root, { recursive: false, mode: 0o700 });
fs.mkdirSync(path.join(root, "blobs"));
fs.mkdirSync(cache, { recursive: true, mode: 0o700 });
if (fs.realpathSync(cache) !== cache || fs.lstatSync(cache).isSymbolicLink())
  throw Error("Unsafe blob cache");
const revisions = [
  ...new Set([
    request.Evidence.merge_base_sha,
    request.Evidence.head_sha,
    request.Evidence.base_sha,
    request.Settings.PolicyRevision,
  ]),
];
const manifest = {
  version: 1,
  evidence: request.Evidence,
  policy: request.Settings.PolicyRevision,
  entries: [],
  blobs: {},
  required: [],
  generated: request.GeneratedProof || null,
};
const identities = new Map();
const objects = new Map();
manifest.generated_unverified = [];
let total = 0;
for (const revision of revisions) {
  if (!/^[a-f0-9]{40}$/.test(revision))
    throw Error("Invalid immutable revision");
  const tree = new TextDecoder("utf-8", { fatal: true })
    .decode(
      execFileSync("git", ["ls-tree", "-rz", "--full-tree", revision], {
        maxBuffer: 134217728,
        timeout: 30000,
      }),
    )
    .split("\0")
    .filter(Boolean);
  const blobs = tree.filter((row) => row.split(" ")[1] === "blob");
  const sizes = new Map(
    blobs.length
      ? execFileSync(
          "git",
          [
            "cat-file",
            "--batch-check=%(objectname) %(objecttype) %(objectsize)",
          ],
          {
            input:
              blobs.map((row) => row.split("\t")[0].split(" ")[2]).join("\n") +
              "\n",
            encoding: "utf8",
            maxBuffer: 134217728,
            timeout: 30000,
          },
        )
          .trim()
          .split("\n")
          .map((row) => {
            const match = /^([a-f0-9]{40}) (blob|commit) ([0-9]+)$/.exec(row);
            if (!match || !Number.isSafeInteger(Number(match[3])))
              throw Error("Invalid Git object size");
            return [match[1], Number(match[3])];
          })
      : [],
  );
  for (const row of tree) {
    const match = /^(\d+) (blob|commit) ([a-f0-9]{40})\t([\s\S]+)$/.exec(row);
    if (!match) throw Error("Unsupported Git tree entry");
    const [, mode, type, oid, name] = match;
    if (
      name.split("/").some((part) => !part || part === "." || part === "..") ||
      name.startsWith("/") ||
      name.includes("\\")
    )
      throw Error("Unsafe tracked path");
    const id = hash(Buffer.from(`${revision}\0${name}`));
    manifest.entries.push({ id, revision, path: name, mode, oid, type });
    identities.set(`${revision}\0${name}`, id);
    objects.set(id, oid);
    if (type !== "blob" || manifest.blobs[oid]) continue;
    manifest.blobs[oid] = { bytes: sizes.get(oid) };
  }
}
const required = new Set();
const files = request.FileList.map((file) => {
  if (typeof file.filename !== "string")
    throw Error("Invalid changed file identity");
  const previous = file.previous_filename || file.filename;
  const sources = {};
  for (const [phase, revision, name, absent] of [
    [
      "before",
      request.Evidence.merge_base_sha,
      previous,
      file.status === "added",
    ],
    [
      "after",
      request.Evidence.head_sha,
      file.filename,
      file.status === "removed",
    ],
    ["target", request.Evidence.base_sha, previous, true],
    ["target_destination", request.Evidence.base_sha, file.filename, true],
  ]) {
    const id = identities.get(`${revision}\0${name}`);
    if (!id && !absent) throw Error("Required changed source missing");
    if (id) {
      if (!Object.hasOwn(request.GeneratedProof?.files || {}, file.filename))
        required.add(id);
      sources[phase] = id;
    } else sources[phase] = null;
  }
  if (
    file.filename.startsWith("Documentation/Planning/Generated/") &&
    !Object.hasOwn(request.GeneratedProof?.files || {}, file.filename) &&
    (request.Settings.ReviewMode === "adaptive-diff" ||
      Object.values(sources).some(
        (id) => id && manifest.blobs[objects.get(id)]?.bytes > 160000,
      ))
  )
    manifest.generated_unverified.push(file.filename);
  return {
    ...(Object.hasOwn(request.GeneratedProof?.files || {}, file.filename)
      ? { verified_generated: request.GeneratedProof.files[file.filename] }
      : {}),
    path: file.filename,
    status: file.status,
    ...(file.previous_filename ? { previous_path: previous } : {}),
    sources,
  };
});
if (files.length !== request.FileList.length)
  throw Error("Changed source inventory mismatch");
const policies = [
  "AGENTS.md",
  "Roadmap.md",
  ".agents/skills/standard-pr-practice/SKILL.md",
  "Documentation/Planning/Generated/Tasks.md",
  "Documentation/Planning/Generated/Deliveries.md",
  "Documentation/Reference/Operations/CadSuccessCriteria.md",
];
const policy = policies.map((name) => {
  const id = identities.get(`${request.Settings.PolicyRevision}\0${name}`);
  if (!id) throw Error(`Required policy missing: ${name}`);
  required.add(id);
  return { path: name, id };
});
manifest.required = [...required];
const needed = new Set(manifest.required.map((id) => objects.get(id)));
for (const [oid, metadata] of Object.entries(manifest.blobs).sort(
  (a, b) => Number(needed.has(b[0])) - Number(needed.has(a[0])),
)) {
  const unavailable =
    metadata.bytes > 134217728
      ? "Source exceeds the 128 MiB reader capacity"
      : total + metadata.bytes > 17179869184
        ? "Source exceeds the remaining bundle storage capacity"
        : null;
  if (unavailable) {
    manifest.blobs[oid] = { ...metadata, text: false, unavailable };
    continue;
  }
  manifest.blobs[oid] = StoreBlob(oid, root, cache);
  total += metadata.bytes;
}
for (const entry of manifest.entries) {
  if (entry.type !== "blob")
    entry.unavailable =
      "Git submodule source is outside the selected repository snapshots";
  if (manifest.blobs[entry.oid]?.unavailable)
    entry.unavailable = manifest.blobs[entry.oid].unavailable;
}
const unavailable = manifest.entries.filter(
  (entry) => required.has(entry.id) && entry.unavailable,
);
if (request.Settings.ReviewMode === "adaptive-diff") {
  manifest.review_scope = ScopeDiff(request);
  manifest.scoped_inputs = ScopeInputs(manifest, request, root);
  manifest.scoped_references = ScopeReferences(manifest, request, root);
  manifest.review_scope.generated_inputs_complete =
    manifest.scoped_inputs.complete;
  manifest.review_scope.planning_input_files =
    manifest.scoped_inputs.files.length;
  manifest.scoped_policy = ScopePolicy(manifest, policy, root);
  const material = ScopeMaterial(manifest, files);
  ScopeBudget(manifest, request, unavailable, material.required);
  const selected = new Set(
    manifest.review_scope.files
      .filter((entry) => !entry.truncated)
      .map((entry) => entry.path),
  );
  const unconditional = new Set(material.unconditional);
  manifest.review_scope.material_excluded = material.required.filter(
    (name) => unconditional.has(name) || !selected.has(name),
  );
}
const content = JSON.stringify(manifest);
fs.writeFileSync(path.join(root, "Manifest.json"), content, {
  flag: "wx",
  mode: 0o400,
});
process.stdout.write(
  JSON.stringify({
    sha256: hash(Buffer.from(content)),
    entries: manifest.entries.length,
    blobs: Object.keys(manifest.blobs).length,
    bytes: total,
    required: manifest.required.length,
    required_unavailable: unavailable,
    required_unavailable_count: new Set(unavailable.map((entry) => entry.path))
      .size,
    generated_unverified: manifest.generated_unverified,
    policy,
    ...(manifest.review_scope
      ? {
          review_scope: manifest.review_scope,
          scope_policy_complete: manifest.scoped_policy.complete,
          scope_references_complete: manifest.scoped_references.complete,
        }
      : {}),
    files,
  }),
);
