const { mkdirSync, writeFileSync } = require("node:fs");
const { rootCertificates } = require("node:tls");

if (!rootCertificates.length)
  throw new Error("The pinned runtime has no certificate authorities");
if (process.argv.length !== 2)
  throw new Error("Certificate output is fixed by the runtime image");
mkdirSync("/etc/ssl/certs", { recursive: true });
writeFileSync(
  "/etc/ssl/certs/ca-certificates.crt",
  rootCertificates.join("\n") + "\n",
  {
    mode: 0o644,
  },
);
