# Gap pipeline inventory and restart brief

`re/automation/Planning/GapPipeline.json` inventories the checked-in pipeline and the eleven requested work packages. The `state` values describe the tree, not a running service. Owners without explicit assignments, both Windows host paths, and live project synchronization are unknown. The register does not replace the project's owning scope registers. The status command checks listed paths, Python function definitions, static call/import references and launch references. These checks do not prove dynamic dispatch, host deployment, correctness, or native acceptance.

`PipelineStatus.py --config CONFIG` reuses GapProgress's current evidence verification and checks recorded PID creation identities before displaying workers as running. It groups ledger states by stage; queued includes work that still needs configuration. It shows blocked reasons, attempts, typed owner and accountable owner separately, next action and evidence paths. `--supervisor Supervisor.json` checks child identities against adjacent `Attempts.json`; without matching identities their state is unknown. `--exposure REPORT.json` reports recorded exposure/holds without revalidating that report. `--json` includes all blocked entries; text shows twelve by default, configurable with `--limit`. An absent supervisor, exposure, store, or config is unknown, not healthy. `--store STORE` uses a cached report and does not claim current verified progress. Config-based status can reconcile the controller ledger; see the [status gotcha](../../../Gotchas/Research/Planning/GapStatusReconcilesLedger.md).

Discovery results are not accepted capabilities. This command reports zero accepted capabilities: no supported capability-acceptance gate is established here. A qualified independent rule is not a native conversion acceptance. Exit 0 means a current report was obtained and the register passed structural checks, not that work is unblocked; 3 means runtime status is unknown, 1 means register validation or command refusal, and 2 means invalid arguments.

## Commands actually exercised

The following Linux commands used Python 3.14, a clean runner at `5f2201f01dd43bc018e80132b1d49329fb0eb3a2`, the clean `/tmp/reader753` checkout at `1a79a30326a9d241f4a913b9d3ac23ccf77114a8`, and a new temporary directory. Those temporary paths are not durable. Do not use reserved V8, hidden canary, P05 or revolve-holdout content as inputs. Do not run a capture, provider or native process without the separate owner and authorization.

Setup of the offline reader profile, followed by the read and rank commands:

```sh
T=$(mktemp -d /tmp/gappipeline.XXXXXX)
ROOT=$(pwd)
/tmp/py314/bin/python -B - "$T" "$ROOT" <<'PY'
import json, sys
from pathlib import Path
p, root = Path(sys.argv[1]), Path(sys.argv[2])
config = {'root': str(root), 'revision': '5f2201f01dd43bc018e80132b1d49329fb0eb3a2',
          'reader': {'root': '/tmp/reader753', 'revision': '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'},
          'working_only': True}
(p / 'Runner.json').write_text(json.dumps(config))
PY
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/RunSolidWorks.py --config "$T/Runner.json" re/solidworks/examples/.SLDPRT/example.SLDPRT
RUN=$(find "$T/Runs" -mindepth 1 -maxdepth 1 -type d | head -1)
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RankGaps.py --run "$RUN" --output "$T/ranked" --exposure-unchecked
```

The runner requires clean `re/automation` and `src` at the specified runner revision; use a clean trusted checkout and its exact revision for a new run. This read exited 0 with one research document and zero holds. Ranking exited 0. Neither establishes conversion support.

Set up a controller with **no workers**, then wake and inspect it:

```sh
/tmp/py314/bin/python -B - "$T" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
config = {'selection': str(p / 'ranked/Selection.json'), 'ranking': str(p / 'ranked/Ranking.json'),
          'store': str(p / 'store'), 'stop_marker': str(p / 'Stop.json'), 'workers': {}}
(p / 'GapConfig.json').write_text(json.dumps(config, indent=2))
PY
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapProgress.py --config "$T/GapConfig.json" wake
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapProgress.py --config "$T/GapConfig.json" status
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/PipelineStatus.py --config "$T/GapConfig.json" --limit 2
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/GapProgress.py --config "$T/GapConfig.json" wake
```

These returned 0; 32 decisions waited, all blocked, with zero attempts and zero accepted capabilities. The second wake did not repeat work. Real worker commands must be separately reviewed and explicitly configured; the selection cannot authorize capture.

For recovery verification, a five-decision **synthetic** selection was derived from that stock-only read, with four decisions relabeled for a fixture worker and one for a native owner. This command used that fixture, not a native host:

```sh
/tmp/py314/bin/python -B - "$T" <<'PY'
import hashlib, json, sys
from pathlib import Path
p = Path(sys.argv[1])
d = p / 'recovery-input'
d.mkdir()
rank = json.loads((p / 'ranked/Ranking.json').read_text())
selection = json.loads((p / 'ranked/Selection.json').read_text())
rank['ranked'] = rank['ranked'][:5]
selection['decisions'] = selection['decisions'][:5]
for i, row in enumerate(selection['decisions']):
    row['decision'] = 'investigate_reader' if i < 4 else 'executable'
r = d / 'Ranking.json'
r.write_text(json.dumps(rank))
selection['ranking_sha256'] = hashlib.sha256(r.read_bytes()).hexdigest()
(d / 'Selection.json').write_text(json.dumps(selection))
PY
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGapProgress.py --ranking "$T/recovery-input/Ranking.json" --selection "$T/recovery-input/Selection.json" --output "$T/recovery-check"
```

It exited 0 after exercising interrupted claims and settlement, concurrent wakes, orphan fencing, changed evidence, changed reader revisions and the stop marker. In a real interrupted store, retain the ledger and receipts, inspect the worker and identity, and use the existing wake/recovery path; do not delete the ledger or repeat the same attempt to bypass its guard.

A separate synthetic worker verified one evidence result; changing its evidence made status report zero verified results and an evidence-changed hold. A live sleeping fixture appeared as one identity-verified worker; an exited fixture and an exited supervisor child did not appear running. A missing config returned unknown/3, and a register naming a nonexistent function returned 1. No Windows host, SOLIDWORKS, model provider, production decoder/encoder, blind qualification, or native acceptance was exercised.
