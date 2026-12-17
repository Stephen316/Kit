# Pinned JSON uses UTF-8 on Windows

## Expectation

Compatibility checks can reopen the research reader's JSON documents on Windows.

## Observed behavior

The V8 component document contains non-ASCII text.
Python 3.14.6 on this Windows host used `cp1252` for `Path.read_text()` without an explicit encoding.
The read raised `UnicodeDecodeError` before typed document reconstruction.

## Resolution

Read research JSON with `encoding="utf-8"`, or pass bytes to the JSON decoder.
The component-link compatibility helpers now use explicit UTF-8 for typed document reconstruction.
See [the component-link change](../../../Changes/Research/Readers/Assembly/PinnedComponentLinks.md).
