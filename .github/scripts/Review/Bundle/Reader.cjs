const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const readline = require("node:readline");
const zlib = require("node:zlib");
const { FindReferences } = require("./References.cjs");
const { BundlePath, ReadFile } = require("./BundlePath.cjs");
const root = BundlePath(
  process.argv[2],
  process.argv[2] === "/sources" ? ["/sources"] : [process.cwd()],
  true,
);
const receipt = BundlePath(
  process.argv[3],
  process.argv[3] === "/coverage/Reads.jsonl" ? ["/coverage"] : [process.cwd()],
  false,
);
const expected = process.argv[4];
const digest = (bytes) =>
  crypto.createHash("sha256").update(bytes).digest("hex");
function safeRead(name) {
  const target = path.join(root, name);
  if (fs.realpathSync(path.dirname(target)) !== path.dirname(target))
    throw Error("Bundle directory cannot be a symlink");
  return ReadFile(target, 135266304);
}
const raw = safeRead("Manifest.json");
if (!/^[a-f0-9]{64}$/.test(expected) || digest(raw) !== expected)
  throw Error("Manifest integrity failure");
const manifest = JSON.parse(raw);
const entries = new Map(manifest.entries.map((entry) => [entry.id, entry]));
if (entries.size !== manifest.entries.length)
  throw Error("Duplicate source identity");
let output;
try {
  output = fs.openSync(receipt, "wx", 0o600);
  fs.writeSync(output, JSON.stringify({ manifest: expected }) + "\n");
  fs.fsyncSync(output);
} catch (error) {
  if (error.code !== "EEXIST") throw error;
  output = fs.openSync(
    receipt,
    fs.constants.O_RDWR |
      fs.constants.O_APPEND |
      fs.constants.O_NOFOLLOW |
      fs.constants.O_NONBLOCK,
  );
  const info = fs.fstatSync(output);
  if (!info.isFile() || info.size > 134217728)
    throw Error("Invalid coverage receipt");
  const existing = fs.readFileSync(output, "utf8");
  if (
    !existing.endsWith("\n") ||
    JSON.parse(existing.split("\n", 1)[0]).manifest !== expected
  )
    throw Error("Coverage receipt binding mismatch");
}
function integer(value, maximum) {
  if (!Number.isSafeInteger(value) || value < 0 || value > maximum)
    throw Error("Invalid bounded range");
  return value;
}
function blob(entry) {
  if (entry.type !== "blob" || !/^[a-f0-9]{40}$/.test(entry.oid))
    throw Error("Not a readable blob");
  if (manifest.blobs[entry.oid]?.unavailable)
    throw Error("Source is explicitly unavailable within trusted capacity");
  const bytes = zlib.gunzipSync(safeRead(`blobs/${entry.oid}`), {
    maxOutputLength: 134217728,
  });
  const identity = manifest.blobs[entry.oid];
  if (bytes.length !== identity.bytes || digest(bytes) !== identity.sha256)
    throw Error("Blob integrity failure");
  return bytes;
}
function call(name, args) {
  if (!args || typeof args !== "object" || Array.isArray(args))
    throw Error("Arguments required");
  if (name === "inventory") {
    if (
      args.query !== undefined &&
      (typeof args.query !== "string" || args.query.length > 256)
    )
      throw Error("Invalid path query");
    if (args.revision !== undefined && !/^[a-f0-9]{40}$/.test(args.revision))
      throw Error("Invalid revision");
    const matches = manifest.entries.filter(
      (entry) =>
        (!args.query || entry.path.includes(args.query)) &&
        (!args.revision || entry.revision === args.revision),
    );
    const start = integer(args.start, matches.length);
    let end = Math.min(matches.length, start + 50);
    while (
      end > start &&
      Buffer.byteLength(JSON.stringify(matches.slice(start, end))) > 13000
    )
      end--;
    if (end === start && start < matches.length)
      throw Error("Inventory entry exceeds delivery capacity");
    return {
      entries: matches.slice(start, end),
      total: matches.length,
      next: end < matches.length ? end : null,
    };
  }
  if (name === "references") return FindReferences(manifest, args, blob);
  if (!/^[a-f0-9]{64}$/.test(args.id) || !entries.has(args.id))
    throw Error("Unknown source ID");
  const entry = entries.get(args.id);
  const bytes = blob(entry);
  const start = integer(args.start, bytes.length);
  if (name === "search") {
    if (
      typeof args.query !== "string" ||
      !args.query.length ||
      args.query.length > 256
    )
      throw Error("Invalid literal query");
    const end = Math.min(bytes.length, start + 65536);
    return {
      id: args.id,
      start,
      end,
      offset: bytes.subarray(start, end).indexOf(Buffer.from(args.query)),
      next:
        end < bytes.length
          ? Math.max(start + 1, end - Buffer.byteLength(args.query) + 1)
          : null,
    };
  }
  if (name !== "read") throw Error("Unknown tool");
  const length = integer(args.length, 16384);
  if (!length && bytes.length) throw Error("Empty range");
  let end = Math.min(bytes.length, start + length);
  if (manifest.blobs[entry.oid].text) {
    if (start < bytes.length && (bytes[start] & 0xc0) === 0x80)
      throw Error("Start splits a unicode character");
    while (end < bytes.length && (bytes[end] & 0xc0) === 0x80) end--;
  }
  if (start === end && bytes.length) throw Error("Empty range");
  while (true) {
    const isText = manifest.blobs[entry.oid].text;
    const result = {
      id: args.id,
      oid: entry.oid,
      start,
      end,
      total: bytes.length,
      encoding: isText ? "utf8" : "base64",
      ...(isText
        ? { text: bytes.subarray(start, end).toString("utf8") }
        : { content: bytes.subarray(start, end).toString("base64") }),
      next: end < bytes.length ? end : null,
    };
    if (Buffer.byteLength(JSON.stringify(result)) <= 24000) {
      fs.writeSync(
        output,
        JSON.stringify({
          id: args.id,
          start,
          end,
          sha256: manifest.blobs[entry.oid].sha256,
        }) + "\n",
      );
      fs.fsyncSync(output);
      return result;
    }
    end = start + Math.floor((end - start) / 2);
    if (manifest.blobs[entry.oid].text)
      while (end < bytes.length && (bytes[end] & 0xc0) === 0x80) end--;
    if (end <= start) throw Error("Source range exceeds delivery capacity");
  }
}
const schemas = [
  [
    "references",
    "Find literal references across all tracked text at one immutable revision with an explicit continuation cursor",
    {
      query: { type: "string", minLength: 1, maxLength: 256 },
      revision: { type: "string", pattern: "^[a-f0-9]{40}$" },
      start: { type: "integer", minimum: 0 },
    },
    ["query", "revision", "start"],
  ],
  [
    "inventory",
    "List immutable source identities, fifty per page",
    {
      start: { type: "integer", minimum: 0 },
      query: { type: "string", maxLength: 256 },
      revision: { type: "string", pattern: "^[a-f0-9]{40}$" },
    },
    ["start"],
  ],
  [
    "read",
    "Read up to 16384 immutable source bytes; text is delivered once as UTF-8 and binary as base64",
    {
      id: { type: "string" },
      start: { type: "integer", minimum: 0 },
      length: { type: "integer", minimum: 0, maximum: 16384 },
    },
    ["id", "start", "length"],
  ],
  [
    "search",
    "Search literal bytes in one source page; search does not count as full coverage",
    {
      id: { type: "string" },
      start: { type: "integer", minimum: 0 },
      query: { type: "string", maxLength: 256 },
    },
    ["id", "start", "query"],
  ],
];
const lines = readline.createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});
lines.on("line", (line) => {
  let request;
  try {
    if (Buffer.byteLength(line) > 8192)
      throw Error("Request exceeds protocol limit");
    request = JSON.parse(line);
    if (request.id === undefined) return;
    let result;
    if (request.method === "initialize")
      result = {
        protocolVersion: "2024-11-05",
        capabilities: { tools: {} },
        serverInfo: { name: "kit-reader", version: "1" },
      };
    else if (request.method === "tools/list")
      result = {
        tools: schemas.map(([name, description, properties, required]) => ({
          name,
          description,
          annotations: {
            readOnlyHint: true,
            destructiveHint: false,
            openWorldHint: false,
          },
          inputSchema: {
            type: "object",
            properties,
            required,
            additionalProperties: false,
          },
        })),
      };
    else if (request.method === "ping") result = {};
    else if (request.method === "tools/call")
      result = {
        content: [
          {
            type: "text",
            text: JSON.stringify(
              call(request.params.name, request.params.arguments),
            ),
          },
        ],
      };
    else throw Error("Unsupported protocol method");
    if (request.method === "initialize" || request.method === "tools/list") {
      fs.writeSync(output, JSON.stringify({ event: request.method }) + "\n");
      fs.fsyncSync(output);
    }
    process.stdout.write(
      JSON.stringify({ jsonrpc: "2.0", id: request.id, result }) + "\n",
    );
  } catch {
    process.stdout.write(
      JSON.stringify({
        jsonrpc: "2.0",
        id: request?.id ?? null,
        error: {
          code: -32602,
          message:
            "Reader refused request: invalid range, identity, method or integrity",
        },
      }) + "\n",
    );
  }
});
