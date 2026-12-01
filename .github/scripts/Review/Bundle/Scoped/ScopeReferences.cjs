const { ReadSource } = require("./ReadSource.cjs");

function ScopeReferences(manifest, request, root) {
  const body = request.Description || request.Evidence.body || "";
  const requiredLabels = new Set();
  for (const use of body.matchAll(
    /\[([^\]\n]+)\](?:\[([^\]\n]*)\])?(?![:(])/g,
  )) {
    if (RequiredReference(body, use))
      requiredLabels.add(ReferenceLabel(use[2] || use[1]));
  }
  const matches = [
    ...body.matchAll(
      /\[[^\]\n]*\]\(([^)\n]+)\)|^ {0,3}\[([^\]\n]+)\]:\s*(\S+)|https:\/\/[^\s<>)]+/gm,
    ),
  ];
  const definitions = new Set(
    matches
      .filter((match) => match[2])
      .map((match) => ReferenceLabel(match[2])),
  );
  const files = [];
  let used = 0;
  let missing =
    Math.max(0, matches.length - 64) +
    [...requiredLabels].filter((label) => !definitions.has(label)).length;
  for (const match of matches.slice(0, 64)) {
    const href = (match[1] || match[3] || match[0])
      .trim()
      .replace(/^<|>$/g, "");
    const required =
      RequiredReference(body, match) ||
      (Boolean(match[2]) && requiredLabels.has(ReferenceLabel(match[2])));
    const source = ReferencePath(href, request.Evidence);
    const content = href.startsWith("#")
      ? ""
      : source &&
        ReadSource(manifest, root, source.revision, source.path, 64000 - used);
    const entry = {
      href,
      required,
      revision: source?.revision || null,
      path: source?.path || null,
      available: typeof content === "string",
      content: content ?? null,
    };
    const size = Buffer.byteLength(JSON.stringify(entry));
    if (size > 64000 - used) {
      missing++;
      continue;
    }
    files.push(entry);
    used += size;
  }
  return {
    complete:
      !missing && files.every((file) => !file.required || file.available),
    limit_bytes: 64000,
    selected_bytes: used,
    missing,
    files,
  };
}

function ReferenceLabel(label) {
  return label.trim().replace(/\s+/g, " ").toLowerCase();
}

function RequiredReference(body, match) {
  const before = body.slice(0, match.index);
  const section = [
    ...before.matchAll(
      /^ {0,3}(?:#{1,6}[ \t]+[^\n]+|[^\n]+:[ \t]*|[^\n]+\r?\n {0,3}(?:={3,}|-{3,})[ \t]*)$/gm,
    ),
  ].at(-1)?.[0];
  return /acceptance|attest|oracle|evidence|receipt|qualif|native|verif|measur|\btested\b|\bpassed\b|\bvalidated\b/i.test(
    `${section || ""}\n${before.split(/\r?\n[ \t]*\r?\n/).at(-1)}${body.slice(match.index).split(/\r?\n[ \t]*\r?\n/)[0]}`,
  );
}

function ReferencePath(href, evidence) {
  if (href.startsWith("#")) return null;
  let revision = evidence.head_sha;
  let name = href.split("#")[0];
  try {
    if (/^[a-z][a-z0-9+.-]*:/i.test(href)) {
      const url = new URL(href);
      const parts = url.pathname.split("/").filter(Boolean);
      if (
        url.protocol !== "https:" ||
        url.hostname !== "github.com" ||
        parts.slice(0, 2).join("/").toLowerCase() !==
          (process.env.GITHUB_REPOSITORY || "").toLowerCase() ||
        parts[2] !== "blob"
      )
        return null;
      revision = parts[3] === evidence.base_ref ? evidence.base_sha : parts[3];
      if (
        !/^[a-f0-9]{40}$/.test(revision) ||
        ![
          evidence.head_sha,
          evidence.base_sha,
          evidence.merge_base_sha,
          evidence.policy_sha,
        ].includes(revision)
      )
        return null;
      name = parts.slice(4).join("/");
    }
    name = decodeURIComponent(name).replace(/^\.\//, "");
  } catch {
    return null;
  }
  return { revision, path: name };
}

module.exports = { ScopeReferences };
