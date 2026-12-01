# Planning builder UTF-8 mode

## Expectation

A planning build followed by `--check` should reproduce every generated file exactly.

## Actual behavior

On Windows Python 3.14.6, the builder writes UTF-8 but uses locale-dependent text reads.
Without UTF-8 mode, the immediate freshness check reports eight stale views.
The reported views include Markdown, Mermaid, HTML and SVG outputs with non-ASCII text.
This occurred at base `304b8b6ec5914c0cfcc3aca4fcc0c88d905e6887` during the reader and writer register update.

## Workaround

Set UTF-8 mode before both generation and checking.

```powershell
$env:PYTHONUTF8 = "1"
uv run --locked python re/automation/Planning/Build.py
uv run --locked python re/automation/Planning/Build.py --check
```

Regenerate files after enabling the mode.
Do not edit generated views to satisfy the comparison.
With UTF-8 mode, both commands completed and the freshness check passed.
See the [delivery verification](../../../Changes/Planning/ReaderWriterSwarmDelivery.md).
