# Offline design-decision advice fixture

`GapAdvice.py` is an optional `design_decision` worker for `GapProgress.py`.
Without a configured worker gap progress is unchanged. If configured without
`--fixture-mode`, the worker reports advice disabled and leaves the gap
waiting; deterministic workers can continue. For example, add the following
worker to the existing trusted, owner-private gap progress configuration:

```json
"design_decision": ["/trusted/python", "-B", "/trusted/Kit/re/automation/InferenceGrid/Authoring/Independent/GapAdvice.py", "--ledger", "/private/GapAdvice"]
```

The adapter reconstructs a bounded packet from the pinned selection and ranking.
It sends only an allowed stage, eligible-source count, registered recipe names,
and their enumerated states. Sources, paths, names and file bytes do not enter
it. It checks the corpus split as well as the ranking and refuses reserved
sources, P05 and revolve recipes. A response is either abstention or one listed
recipe with the usable-source and corresponding recipe-state citations. These
facts do **not** determine the correct design; even a valid response is only a
proposal. The controller records `waiting_evidence`, not completion, promotion,
capture authorization or native acceptance.

Only the fixed synthetic provider process is runnable (`--fixture-mode valid`,
etc.). Its decisions reuse the investigator's cumulative reservation journal,
private lock, schema validation, public projection and process controller, in a
separate fixture-only ledger. Identical packets reuse a saved outcome. A killed
process leaves the reservation held; recovery fences an identifiable fixture
process tree and never charges that packet again. Power-loss durability was not
tested. Keep the ledger and configuration under a private trusted owner, do not share the fixture ledger with live decisions, and
inspect interrupted reservations rather than resetting them.

**Live advice has no execution path in this adapter.** It requires separate
bounded operator authorization, an independently pinned executable, and verified
tool-free isolation for that exact executable and environment. In addition,
the approved investigator transport currently accepts only its projection
choice/reason schema, not cited evidence, and uses `subprocess.run` rather than
the controller's process-tree-bounded launch. A reviewed extension of that
existing route and native Windows verification are required before those gates
could be considered. The prior Windows isolation fixture observed `functions.exec`
despite restricted flags; neither a feature listing nor these fixtures proves
live isolation. No model is used as a fallback.

## Offline process verification

On Linux with Python 3.14, the following process check exercised valid and
abstaining responses, malformed and oversized output, extra fields, unlisted
choices, missing, nonexistent and mismatched citations, a contradictory
repeat, unavailable and timed-out processes, stale inputs, SIGKILL after the
reservation with a descendant running, exhausted budget, reserved inputs, and
controller progress with advice disabled or a synthetic proposal. It made zero
live provider calls and did not establish native CAD acceptance:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapAdvice.py --selection /tmp/final/Selection.json --ranking /tmp/final/Ranking.json --output /tmp/gap-advice-check-v7
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapProgress.py --windows-argument-check
```

The second command traces real Windows launch preparation, job attributes,
resume and cleanup with a stubbed kernel on Linux; the adapter check also
exercises its suspended-before-identity launch order with a stub process. Neither
is native Windows proof. On a Windows 10+ host with Python 3.14 and the locked
pywin32 extra, the operator can run the following **offline-only** command after
placing the matched non-reserved inputs at the named paths and choosing an unused
output directory; it runs the synthetic process, not a model:

```powershell
py -3.14 -B re\automation\InferenceGrid\Authoring\Independent\CheckGapAdvice.py --selection C:\KitResearch\Selection.json --ranking C:\KitResearch\Ranking.json --output C:\KitResearch\GapAdviceCheck
```

The POSIX SIGKILL case is not run on Windows. Windows process and descendant
cleanup, host isolation and live provider authorization remain unverified.
