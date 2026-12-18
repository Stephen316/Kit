# Owned tangent fillet capture

The tangent fillet challenge uses the catalogue SOLIDWORKS launcher and its
owned-process lifecycle. One fixture allowance covers at most one author
startup and one separate read-only reopen startup on the pinned build. The
reopen phase requires the sealed author receipt and all three unchanged saves.
Each phase consumes its charge once before starting SOLIDWORKS. An interrupted
or failed attempt holds the spent allowance. Completed receipts can be replayed
without another launch.

The owner supplies a pinned fixture request, the guard status SHA-256, and
the following profile fields.

| Field | Value |
| --- | --- |
| `config` | Absolute experiment configuration path beside `Status.json` |
| `sha256` | Exact experiment configuration SHA-256 |
| `directory` | Existing empty owner output directory outside the capture checkout |
| `capture_budget` | `1`, with `tangent_fixture_capture_budget: 1` also explicit in the pinned experiment configuration |

The configuration also pins the clean capture checkout and fresh-process
desktop host. Use the existing `ProgressCapture/Owner.sqlite3` guard lock.
The fixture charge is recorded beside that lock and is scoped to the guard.
The crossed-angle experiment keeps its existing budget.

```powershell
python -I -B re/automation/InferenceGrid/Authoring/Independent/TangentFixtureDispatch.py --profile PROFILE --request REQUEST --request-sha256 REQUEST_SHA256 --snapshot STATUS_SHA256
```

The command inspects admission without writing or starting CAD. An authorized
owner calls `TangentFixtureDispatch.Dispatch(profile, request_path,
request_sha256, snapshot, live=True)` to advance an admitted fixture. The
launcher rejects a missing live owner or charge, an active stop, a changed
request or host, and a consumed phase. Keep the fixture admission, the phase
receipts, and the full capture directory for subsequent evidence review.

Verification at `7fede9cc4ec190dc9ac9693f037b0972fa4312fd` used the retained
SOLIDWORKS 34.4.1 host configuration and guard snapshot
`4a0bdd64abbba8659c31f9ebca841cb93c6e5f2c7ee7912316c593f4e1d96f8a`.
Two fresh Windows PowerShell processes compiled the ordinary and both tangent
phases and produced identical receipts with SHA-256
`b8fe5f960999d0883f31c4d54fec64ad358d8e68f448307dbf123e2c7d589d1f`.
The launcher refused a tangent phase without its gate. Isolated Python
processes exercised one successful consume and refusals for a repeated phase,
unsealed author, mismatched host, stopped guard, missing owner and zero budget.
The scratch scope process receipt has SHA-256
`18b1e84735938b4f478bcd1a0176ef2d8454007cf61eb5536477ceb629858b52`.
The SOLIDWORKS process inventory remained empty. The runtime owner allowance
remains zero and native discrimination remains unmeasured.
