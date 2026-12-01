const { readFileSync } = require("node:fs");
const { connect } = require("node:tls");

const Socket = connect({
  host: "chatgpt.com",
  port: 443,
  servername: "chatgpt.com",
  ca: readFileSync("/etc/ssl/certs/ca-certificates.crt"),
});
Socket.setTimeout(30000, () => Socket.destroy(new Error("TLS timed out")));
Socket.on("secureConnect", () => {
  Socket.end();
  process.exitCode = Socket.authorized ? 0 : 1;
});
Socket.on("error", (Failure) => {
  console.error(Failure.message);
  process.exitCode = 1;
});
