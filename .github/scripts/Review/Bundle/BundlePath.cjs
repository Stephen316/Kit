const fs = require("node:fs");
const path = require("node:path");

function BundlePath(value, roots, existing) {
  if (typeof value !== "string" || !value.length || value.includes("\0"))
    throw Error("Invalid bundle path");
  const supplied = path.resolve(
    process.platform === "darwin" && value.startsWith("/var/")
      ? `/private${value}`
      : process.platform === "darwin" && value.startsWith("/tmp/")
        ? `/private${value}`
        : value,
  );
  const allowed = fs.realpathSync(roots[0]);
  const relative = path.relative(allowed, supplied);
  const alphabet =
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._- ".split(
      "",
    );
  const components = [];
  if (relative) {
    for (const component of relative.split(path.sep)) {
      if (
        !component.length ||
        component.length > 255 ||
        component === "." ||
        component === ".."
      )
        throw Error("Invalid bundle path component");
      let name = "";
      for (const character of component) {
        const accepted = alphabet.find((letter) => letter === character);
        if (accepted === undefined)
          throw Error("Unsupported bundle path component");
        name += accepted;
      }
      components.push(name);
    }
  }
  const requested = path.join(allowed, ...components);
  if (path.isAbsolute(relative) || requested !== supplied)
    throw Error("Bundle path leaves the allowed root");
  if (existing && fs.lstatSync(requested).isSymbolicLink())
    throw Error("Bundle paths cannot be symlinks");
  const resolved = existing
    ? fs.realpathSync(requested)
    : path.join(
        fs.realpathSync(path.dirname(requested)),
        path.basename(requested),
      );
  const base = fs.realpathSync(allowed);
  if (resolved !== base && !resolved.startsWith(base + path.sep))
    throw Error("Bundle path leaves the allowed root");
  return resolved;
}

function ReadFile(target, maximum = Number.MAX_SAFE_INTEGER) {
  target = path.resolve(target);
  if (
    !target.startsWith(process.cwd() + path.sep) &&
    !target.startsWith("/sources/")
  )
    throw Error("Bundle file leaves the allowed root");
  const descriptor = fs.openSync(
    target,
    fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK,
  );
  try {
    const stat = fs.fstatSync(descriptor);
    if (!stat.isFile() || stat.size > maximum)
      throw Error("Invalid bundle file");
    const bytes = fs.readFileSync(descriptor);
    if (bytes.length > maximum) throw Error("Invalid bundle file");
    return bytes;
  } finally {
    fs.closeSync(descriptor);
  }
}

module.exports = { BundlePath, ReadFile };
