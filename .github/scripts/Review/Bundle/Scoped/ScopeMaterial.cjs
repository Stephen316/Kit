function MaterialPath(name) {
  return (
    Boolean(name) &&
    (!/\.(py|js|cjs|mjs|jsx|ts|tsx|c|cc|cpp|cxx|h|hpp|hxx|cs|java|kt|kts|rs|go|rb|php|swift|sh|bash|ps1)$/i.test(
      name,
    ) ||
      /acceptance|attestation|oracle|evidence|receipt|verification|measur/i.test(
        name,
      ))
  );
}

function ScopeMaterial(manifest, files) {
  const binary = new Set(
    manifest.entries
      .filter((entry) => manifest.blobs[entry.oid]?.text === false)
      .map((entry) => entry.id),
  );
  const full = new Set(manifest.scoped_inputs.files.map((entry) => entry.path));
  const unavailable = new Set(manifest.review_scope.unavailable_diffs);
  const required = [];
  const unconditional = [];
  for (const file of files) {
    if (file.verified_generated) continue;
    if (
      unavailable.has(file.path) ||
      Object.values(file.sources).some((id) => binary.has(id))
    ) {
      unconditional.push(file.path);
      required.push(file.path);
      continue;
    }
    if (
      !full.has(file.path) &&
      [file.path, file.previous_path].some(MaterialPath)
    )
      required.push(file.path);
  }
  return { required, unconditional };
}

module.exports = { MaterialPath, ScopeMaterial };
