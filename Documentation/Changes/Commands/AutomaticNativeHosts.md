<!--
SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin

This SPDX license identifier and copyright notice must not be
removed, altered, or obscured. Doing so is a material breach of
the PolyForm Strict License 1.0.0 and voids all licenses granted
to you under it immediately and permanently.
-->

# Automatic native verification hosts

`kit run solidworks` and `kit run fusion` retain the existing native verification stage.
The host transport now permits that stage to run on another computer through OpenSSH.
The client CLI can run on Windows, Linux, or macOS.
Native SOLIDWORKS runs on Windows; native Fusion runs on Windows or macOS.
Linux requires a configured native host for these applications.

## Configure a native host once

Install the same committed Kit revision on the client and host.
Install the host package in the Python environment that SSH uses.
Use Python 3.14 and install `pywin32` for a Windows SOLIDWORKS host.
Install and activate the licensed CAD application on its supported host.
Complete vendor sign-in and onboarding there.
Configure ordinary SSH key authentication and verify the host key beforehand.
Kit uses `BatchMode=yes` and does not prompt for passwords or disable host-key checking.

Save owner-private UTF-8 JSON at `~/.kit/verification/Hosts.json`:

```json
{
  "version": 1,
  "hosts": {
    "solidworks": {
      "host": "kit-windows",
      "checkout": "C:/Kit",
      "python": "python",
      "timeout_seconds": 3600
    },
    "fusion": {
      "host": "kit-mac",
      "checkout": "/Users/worker/Kit",
      "python": "python3.14",
      "timeout_seconds": 3600
    }
  }
}
```

Host names can refer to entries in the user's SSH configuration.
Use `chmod 600 ~/.kit/verification/Hosts.json` on Linux and macOS.
Omit an application entry to use its existing local verification path.
The remote checkout must match the client's commit and have clean SDK, CLI, and research sources.
A transport or revision failure refuses verification; it does not fall back to another host.

## Automatic Fusion setup

On first local use, the verifier installer retains existing unrelated add-ins.
A managed verifier upgrade requires the previous installed file's recorded digest.
An altered installation is refused.
Kit discovers the Fusion executable under the vendor's per-user webdeploy directory.
Set `KIT_FUSION_EXECUTABLE` on the host for another installation path.
Kit launches a bootstrap process, and the add-in records its own readiness.
The bootstrap process closes only a session without user documents.
Sign-in, licensing, onboarding, and a hub choice can still require the account owner.
A startup timeout reports pending setup and leaves the application for owner recovery.
Subsequent verification uses the existing fresh-process and healthy-control checks.

## Evidence and limits

The transport binds source and neutral-document hashes before dispatch.
It retains the remote report and all JSON measurement evidence locally.
Local report links point to the retained evidence, including controls and edit lifecycles.
Input and evidence budgets reject oversized batches.
The original decoder's pinned receipts, exclusive ownership, and durable recovery pattern also apply here.
Each native host serializes application batches with an owner lock.
Runs persist under `~/.kit/verification/RemoteRuns`, bound to the complete request and client output identity.
A reconnect for the same run replays its saved evidence without repeating completed CAD operations.
An interrupted run retains its source files and reports an explicit owner-recovery requirement.
New output directories create distinct runs; they do not reuse an earlier acceptance claim.
Remote acceptance uses the same verifier as local acceptance.
Native load, rebuild, dimension edit, restore, save, reopen, controls, and semantic gaps retain their existing rules.
Successful setup or SSH transport does not establish CAD acceptance.

**Required PR acceptance:** test live SOLIDWORKS on Windows and Fusion on Windows/macOS.
Also test Linux dispatch to a supported host, host-key failure, revision mismatch, interruption, and retained evidence.
The user explicitly deferred live CAD testing from this development device to the PR test machines.
These live checks are unexecuted and must not be reported as passed.
