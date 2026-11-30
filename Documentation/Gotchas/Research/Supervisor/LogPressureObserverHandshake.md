# Log pressure needs an observer handshake

The log-pressure integration fixture expected polling `session.json` every 100 ms to observe every successful worker. The supervisor deletes the session directory after accepting a completed result, so a fast noisy worker can finish and disappear before the observer sees it. Candidate `78c5fb3f8d6834896a90569404ef39db394add2e` reported no session despite allowing 30 seconds to wait. A delayed real-process observer reproduced the same assertion after the durable job state had reached `completed`.

The noisy fixture now publishes a readiness marker after writing both 2 MiB streams and waits at most 40 seconds for an observation marker. The parent releases it only after observing both retained logs at exactly 8192 bytes, while continuing to check their upper bound during execution. Final receipt assertions still require exact seen, retained and dropped byte counts. Production cleanup and scheduling are unchanged.

The existing integration passed in 10.00 seconds after the repair. A separate real-process run delayed the observer by eight seconds, confirmed that the session remained running, and then passed every original receipt assertion. Native Linux candidate acceptance remains required. [Rejected candidate report](https://github.com/TryUniCAD/Kit/actions/runs/46491883713/job/142107481766).
