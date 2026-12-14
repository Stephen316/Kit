# Explicit-root programme startup and presets

## Expectation

A desktop authoring preset can appear to configure `kit run --root CHECKOUT solidworks`.

## Observed behavior

Explicit-root commands deliberately bypass saved presets.
This also permits recovery from malformed `RunDefaults.json` files.
The installed CLI must contain the modern programme router before the selected checkout can supply programme defaults.
An older installed CLI still selects its catalogue route.

## Workaround

Install the CLI revision containing the programme router.
The modern programme now selects the private desktop host directly and copies it with `fresh_process` verification.
Use explicit options for another host, or `--offline` for catalogue research.
The original desktop host remains unchanged.
See [native programme defaults](../../../../../Changes/Research/Encoder/Desktop/SolidworksProgrammeNativeDefaults.md).
