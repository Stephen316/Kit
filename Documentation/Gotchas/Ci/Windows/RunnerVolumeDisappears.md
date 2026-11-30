# Windows runner volume disappearance

A dependency build can report `OSError: [Errno 22] Invalid argument` even when its temporary filename is ordinary. In merge candidate `5ae67e125c615a569a7f5725f1d3ef603dcc577f`, the Windows platform shard failed while opening a uv build receipt under `D:\a\_temp`. The runner then also reported that the device containing its own environment-command file did not exist.

This evidence points to the hosted runner volume becoming unavailable before process tests started. Preserve the candidate and job logs and use a fresh runner on the repaired queue candidate. Do not change package behavior, omit platform tests or treat this setup failure as a successful test run. Investigate a recurrence before retrying again.

Evidence: [Windows shard job](https://github.com/TryUniCAD/Kit/actions/runs/46325952392/job/141545057895).
