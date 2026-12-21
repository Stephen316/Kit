# Windows advice executable and feature checks

The supervisor requires a direct executable path and its independently approved SHA-256.
On Windows the path found on PATH can traverse a directory junction. The transport
refused this alias even though its bytes matched the approved test digest. Resolving
the installed path with `Path(shutil.which("codex")).resolve(strict=True)` produced
a direct release path that passed the same check. Inspect that release and pin it
independently. Never follow an upgrade by silently refreshing the trusted digest.

A Windows offline check with Codex CLI 0.179.0 replayed the recorded supervisor
arguments with the final stdin marker replaced by `--help`. The command parsed
and wrote no response. With the same feature flags, `features list` reported
`shell_tool=false` and `unified_exec=true` despite `--disable unified_exec`.
An empty Codex home reproduced the discrepancy. Feature listings alone cannot
establish which tools a live session can invoke.

Keep dispatch disabled until the operator verifies tool isolation for the pinned
release and authorizes the bounded run. Preserve the existing transport restrictions.
The offline check sent zero requests and established neither login nor model availability.
