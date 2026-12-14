# Native catalogue defaults select capture priority

## Expectation

A new catalogue command with a repair profile follows the older serial repair examples before native capture.

## Actual behavior

New native catalogue programmes now select capture priority by default. The older serial example without `--offline` therefore enters the independent capture and repair scheduler instead.

## Workaround

Use `--offline` to select the serial catalogue repair path without native authoring, or `--repair-saved` for a separate offline saved-result repair. Resume an existing programme in its recorded mode. Capture-priority operation keeps its independent native and repair queues and their existing admission and budget requirements.
