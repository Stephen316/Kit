# Link a gap to an existing reader repair ticket

`GapRepairLink.py` turns one gap from `GapProgress.py` into a ticket that
`RepairDispatch.py` already accepts, and collects the result. It adds no repair
system, starts no dispatcher and closes no gap.

## Behavior

- `export` writes an isolated repair folder for one gap fingerprint, holding the
  plan, its capture receipts, the allowed native archives and the ticket. The
  original registry is not changed. Repeating it returns the same binding.
- It refuses reserved, untracked or changed sources, a held or closed gap, a
  different reader pin, and archives outside the gap's sources.
- A ranking may record source paths from another checkout. They are matched to the
  same tracked path here, and the file hash must still agree.
- `collect` reports `repair_pending`, `repair_failed`, `repair_exhausted` or
  `repair_proposed_replay_needed`. A proposal still needs a replay on the original
  parts.

## Use

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/GapRepairLink.py \
  --config GAP_CONFIG --registry-config REGISTRY_CONFIG export GAP_JOB
```

Give the returned `output` and `registry_config` to `RepairDispatch.py`, then run
the same command with `collect` and the original registry configuration.

## Verification

`CheckGapRepairLink.py` passed on macOS. It ran the real dispatcher and baseline
reader with a local fake agent, which made no change, so both attempts were
rejected and collected as `repair_exhausted`. Successful proposals were checked
with constructed receipts only. Windows process, memory and lock modules were
replaced by stand-ins.

## Limitations

- It has not run on Windows or with a real repair agent.
- `RepairDispatch.py` does not record the hash of the ticket and inputs it froze.
  The link therefore cannot prove that a concurrent edit did not change them
  while the dispatcher was starting.
