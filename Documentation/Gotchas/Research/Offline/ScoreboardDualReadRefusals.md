# Both scoreboard read modes can refuse a file

## Expectation

Each strict refusal contributes to the scoreboard's strict refusal totals.

## Observed behavior

The scoreboard lost the strict refusal reason when the public reader also refused the partial read.
The summary counted strict refusals only for files that decoded.

## Workaround

Read `strict_rejection` and `partial_rejection` separately in rejected file rows.
Use `strict_refusals` to count files with a recorded strict refusal, including rejected files.
See the [scoreboard report guide](../../../Changes/Research/Automation/ReadScoreboard.md).
