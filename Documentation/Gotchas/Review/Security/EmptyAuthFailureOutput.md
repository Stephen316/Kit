# Rejected CLI authentication can create an empty output file

Expectation: a rejected authenticated run does not create its final-message output file. Codex CLI 0.171.0 creates a zero-byte file before receiving the controlled HTTP 401 response, then exits with status 1. The queue container fixture therefore failed its file-existence assertion despite correctly rejecting authentication.

Check that output is absent or empty. Continue to require a nonzero exit, controlled 401 evidence, the required source-reader startup and no model or tool execution. Never accept nonempty review output after failed authentication. The existing fixture was reproduced with the pinned CLI and fake credentials; hosted Docker verification remains separate.
