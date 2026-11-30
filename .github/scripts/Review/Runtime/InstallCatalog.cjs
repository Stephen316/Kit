const https = require("node:https");
const crypto = require("node:crypto");
const fs = require("node:fs");

https
  .get(
    "https://raw.githubusercontent.com/openai/codex/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/models-manager/models.json",
    (response) => {
      if (response.statusCode !== 200)
        throw Error(`Catalog HTTP ${response.statusCode}`);
      const chunks = [];
      response.on("data", (chunk) => chunks.push(chunk));
      response.on("end", () => {
        const bytes = Buffer.concat(chunks);
        if (
          crypto.createHash("sha256").update(bytes).digest("hex") !==
          "d50b6749506d97e5f334dbabcb666eb1689f423cf3e88cfabdcf3c536b873068"
        )
          throw Error("Catalog integrity failure");
        const models = JSON.parse(bytes).models.filter(
          (model) => model.slug === "gpt-6.1-terra",
        );
        if (models.length !== 1)
          throw Error("Catalog model missing or duplicated");
        models[0].tool_mode = "direct";
        fs.writeFileSync(
          "/opt/kit-review/Models.json",
          JSON.stringify({ models }),
        );
      });
    },
  )
  .on("error", (error) => {
    throw error;
  });
