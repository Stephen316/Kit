# Review budget fixture needs positive pressure

## Expectation

The generated planning process fixture adds enough body text to exceed the unchanged 900,000-byte context budget before trimming, then proves complete input fits afterward.

## Actual behavior

Preserved planning history increased the fixture's starting context beyond its old 870,000-byte padding target. The current-head reviewer compatibility job stopped with negative padding before testing the budget boundary.

## Workaround

Target 899,000 bytes for the compacted setup and assert that adding the padding to the original context exceeds 900,000 bytes. Keep the existing complete-input, generated-coverage and size assertions, and require the planning source patch to be removed under pressure. This does not increase the actual context budget or admit omitted inputs.

[Failed hosted process job](https://github.com/TryUniCAD/Kit/actions/runs/49344847657/job/151849854302)
