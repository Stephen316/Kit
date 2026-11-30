# Direct MCP reviewer

The reviewer discovers and calls the restricted source reader directly. The image extracts the selected official Codex 0.171.0 model entry from a commit-pinned, SHA-256-verified catalog and changes its tool mode to direct. Code mode and its host are disabled. The configured model, reasoning effort and service tier remain unchanged.

The production reader and ledger validator remain required. Direct transport does not prove model understanding, remote service capability or native CAD acceptance. The loopback model fixture is only used by the process regression; production authentication and HTTPS remain unchanged.

Verification is recorded with the delivery revision and process results.

Local verification on the repair atop PR 416 head `e1033fa642493267f9264cd65209167ac0d4236b` built the image with Docker colima and ran the production collector, reader and validator with Codex 0.171.0 against a loopback Responses fixture. The fixture compared every delivered page with the source bytes, including Unicode, escaped text and binary, and rejected a truncated ledger. This fixture does not invoke a remote model.

Integrated revision `6f4ce46781a55b6de825d9486928b84994bc7531` passed the complete collector, real Codex client, direct source-delivery, validator and container-catalog process regression in 31.18 seconds. Planning freshness passed. Current-head remote CI and configured review remain pending.
