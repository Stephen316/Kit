# A repair queue can lack measurement reports

A queue containing two curve rejections and their timing files produced
an empty snapshot. Only retained `measurements.json` files outside the
top-level repairs directory feed the checker. The old comparison returned
zero successes without raising because the two empty rosters agreed.

Use the complete registry output and check the passing count. Do not copy
timings into the measurement roster. Failed native acquisition still needs
a fresh observation after the repair. See the
[owner replay requirements](../../../../Changes/Research/Supervisor/Runtime/OwnerReplayFloor.md).
