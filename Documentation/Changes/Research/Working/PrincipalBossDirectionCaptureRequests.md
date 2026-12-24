# Capture requests for the held boss direction rule

`DirectionCaptureRequests.py` freezes requests for 12 new parts that could decide
the held `principal-boss-direction-4` rule, and binds the returned parts once. It
runs no capture, no reader and no rule. The rule stays held.

The frozen set is in
`re/automation/Acceptance/PrincipalBossDirectionCapture/`: six off-origin,
asymmetric profiles on the Front, Top and Right planes, normal and reversed, each
saved at two depths. `Operator.md` there tells the person at the SOLIDWORKS
machine what to make and return.

## Behavior

- Direction is computed from the measured volume and centre of mass of the two
  saves, never from the plane name or the reverse flag.
- A build that differs from its request is reported as such.
- Binding needs the split hash and the full commit recorded before capture. It
  refuses duplicates, redirected paths, reserved names and parts already seen in
  the supplied reader and exposure histories.

## Use

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/DirectionCaptureRequests.py bind \
  --split SPLIT_COPY --split-sha256 PIN --frozen-revision FULL_PRE_CAPTURE_COMMIT \
  --captures RETURNED_FOLDER --read-root READER_OUTPUT --exposure EXPOSURE_JSON
```

The split pins the hash of `DirectionCaptureRequests.py`. Changing that file means
freezing and committing a new set before any part is made.

## Verification

`CheckDirectionCaptureRequests.py` passed 75 checks on Linux and macOS with
synthetic records.

## Limitations

No part has been captured. No existing capture program accepts the full request,
so the capture is manual. The histories supplied to the binder limit what it can
detect; Git does not show when a part was made.
