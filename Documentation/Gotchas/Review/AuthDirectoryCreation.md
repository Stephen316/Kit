# The login home must exist before starting Codex

Codex 0.171.0 rejected a nonexistent `CODEX_HOME` before opening the browser login flow.
The error stated that the configured path did not exist.

Create a private directory before assigning it as the dedicated login home:

```sh
mkdir -m 700 /private/tmp/KitReviewerLogin
CODEX_HOME=/private/tmp/KitReviewerLogin codex -c 'cli_auth_credentials_store="file"' login
```

Choose a fresh path when one already contains another login.
The resulting authentication file stays outside the checkout and must never be pasted into a PR, log or ordinary chat.
