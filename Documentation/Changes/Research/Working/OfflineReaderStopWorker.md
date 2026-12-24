# Offline reader stop worker

`ReaderStopWorker.py` investigates an `investigate_reader` job from
`GapProgress.py` with a pinned, read-only reader. It names where the reader
stops and offers a hypothesis. It keeps the gap open, claims no fix, never edits
the reader and never calls a model.

## Behavior

- Admission checks names, canonical paths, regular-file type, the Git index,
  corpus splits and exposure reservations before opening a working part.
- An exact stream offset comes only from a matching `RAISE` event with a live
  cursor and one matching stream. Anything else stays `unresolved`.
- Comparison parts record how often they reached and failed the same guard. A
  part that never reached it is reported as an absence control.
- Reports are staged and published together. An interrupted run can be repeated
  with the same destination and may leave a hidden `.pending-` directory.

## Use

Configure it as the `investigate_reader` worker, or run it directly:

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/ReaderStopWorker.py \
  --reader-root READER --reader-revision REVISION --output NEW_FOLDER \
  --source PART.SLDPRT --reason 'origin chain profile'
```

Pass `--exposure-store DB` when a reservation store is in use.

## Verification

`CheckReaderStops.py` passed 12 of 12 on Linux and on macOS with reader
`1a79a30326a9d241f4a913b9d3ac23ccf77114a8`. It kills a worker and a supervisor,
refuses reserved parts before they are opened, and compares repeated reports byte
by byte. The macOS run used the four gaps the check selects, taken from the
recorded ranking.

## Limitations

It has not run on Windows or on unseen parts. A cause is a hypothesis, and
nothing here establishes native acceptance.
