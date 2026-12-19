# Registry repair commit messages

The registry repair agent ends its response with `SUMMARY: <conventional commit subject>` and a short body describing the root cause and evidence. The dispatcher uses that response for the accepted commit and adds ticket, recipe and failure-class trailers. Without a valid summary it uses `fix(capture): repair <class> for <recipes>`. Integration preserves the message and records the source commit.

The message reflects the agent's explanation and does not establish native qualification. Existing compile and replay gates remain in force.
