function FindReferences(manifest, args, readBlob) {
  if (
    typeof args.query !== "string" ||
    !args.query.length ||
    args.query.length > 256 ||
    !/^[a-f0-9]{40}$/.test(args.revision)
  )
    throw Error("Invalid reference query");
  const sources = manifest.entries.filter(
    (entry) =>
      entry.revision === args.revision &&
      entry.type === "blob" &&
      manifest.blobs[entry.oid].text,
  );
  if (
    !Number.isSafeInteger(args.start) ||
    args.start < 0 ||
    args.start > sources.length
  )
    throw Error("Invalid reference cursor");
  const query = Buffer.from(args.query);
  const hits = [];
  let cursor = args.start;
  let bytes = 0;
  while (
    cursor < sources.length &&
    cursor - args.start < 256 &&
    hits.length < 20 &&
    bytes < 8388608
  ) {
    const entry = sources[cursor];
    const content = readBlob(entry);
    const offset = content.indexOf(query);
    if (offset >= 0) {
      const hit = {
        id: entry.id,
        path: entry.path,
        revision: entry.revision,
        offset,
      };
      if (Buffer.byteLength(JSON.stringify([...hits, hit])) > 13000) {
        if (!hits.length)
          throw Error("Reference identity exceeds delivery capacity");
        break;
      }
      hits.push(hit);
    }
    bytes += content.length;
    cursor++;
  }
  const result = {
    hits,
    scanned_from: args.start,
    scanned_to: cursor,
    total_sources: sources.length,
    unavailable_sources: manifest.entries.filter(
      (entry) => entry.revision === args.revision && entry.unavailable,
    ).length,
    next: cursor < sources.length ? cursor : null,
  };
  if (Buffer.byteLength(JSON.stringify(result)) > 14000)
    throw Error("Reference result exceeds delivery capacity");
  return result;
}

module.exports = { FindReferences };
