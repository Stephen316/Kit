const assert = require("node:assert/strict");

exports.CheckStartup = function (Records, Digest) {
  const [Header, ...Events] = Records.trim().split("\n").map(JSON.parse);
  assert.deepEqual(Header, { manifest: Digest });
  assert.ok(Events.some((Record) => Record.event === "initialize"));
  assert.ok(Events.some((Record) => Record.event === "tools/list"));
  for (const Record of Events) {
    assert.ok(["initialize", "tools/list"].includes(Record.event));
    assert.deepEqual(Record, { event: Record.event });
  }
};
