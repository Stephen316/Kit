# Independent switch challenge authoring

ProgressCapture accepts the existing typed fillet recipe and reviewed switch options.
It retains the pinned source, idle owner, held scope, duplicate claim and fresh reopen requirements.
This change does not start capture or alter the supervisor.

## Prepare a request offline

Create an absolute JSON request file with `case`, `discriminator` and `snapshot`.
Use the current guard status SHA-256 for `snapshot` before requesting native capture.
Offline preparation validates its syntax only; it does not authorize capture.

For tangent propagation, use this case:

```json
{
  "recipe": "fillet-constant",
  "parameters": { "radius_mm": 2.731 },
  "options": { "variant": "tangent-chain-off" }
}
```

Use `baseline` for the otherwise identical propagation-on control.
Omitting `options` also selects the baseline.
The radius remains subject to the existing 0.5–5 mm compiler domain.

For independent offset reversal, use this case:

```json
{
  "recipe": "extrude-offset-start",
  "parameters": { "offset_mm": -7.319, "depth_mm": 13.127 },
  "options": { "direction": 1 }
}
```

The offset sign controls start reversal; its absolute value controls the offset distance.
Set `direction` to `1` or `-1` independently to control the extrusion direction.
Keep the depth and profile unchanged when comparing reversal states.
The compiler emits the typed start flag and the existing native builder applies it.

Run the script from a trusted checkout:

```text
python -I -B re/automation/InferenceGrid/Authoring/ProgressCapture.py --prepare-only ABSOLUTE_REQUEST_JSON
```

The command prints the normalized case and feature as JSON.
It loads the checkout's real recipe compiler without importing the native batch runner.
It does not read the capture configuration, verify the live snapshot or create a claim.
Unsupported options, supplied programs and invalid numeric domains fail before native work.
Other existing recipe requests retain their numeric-only controls.

## Verification and limits

The process compatibility tests live under `tests/Research/Inference/Authoring/Progress/`.
They use the real preparation command and catalogue planner, through the existing complete-suite execution path.
On Python 3.14.6, all 16 process checks passed: six switch cases and ten refused requests.
Both fillet states and all four offset-sign/direction combinations survived catalogue preparation unchanged.
The prepared catalogue directories contained no execution store.
Native switch measurements, decoder rules, conversion qualification and merge-group acceptance remain separate.
