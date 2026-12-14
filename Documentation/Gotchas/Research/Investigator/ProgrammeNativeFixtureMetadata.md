# Native programme fixture needs runtime metadata

## Expectation

The disposable programme startup fixture reaches the host and offline routing checks.

## Actual behavior

The combined runtime metadata preflight rejects the fixture checkout before those checks because it lacks `pyproject.toml` and `uv.lock`. All four native startup process scenarios fail at that earlier boundary.

## Workaround

Give this disposable checkout nonempty metadata placeholders before invoking the programme. Keep the missing-host and offline assertions unchanged. The seven existing startup, revision-control and exhausted-work process scenarios passed after the shared fixture repair without launching CAD.
