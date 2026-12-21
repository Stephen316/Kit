# A controller generation can reset the attempt count

A changed input fingerprint increments the controller generation and resets its per-generation attempts. A one-attempt job alone cannot establish that the experiment has never run. Check the original generation, complete attempt history and [durable launch record](../../Changes/Research/ProjectionLaunch.md). Keep the frozen catalogue bytes as well as the seal. A matching ledger checkpoint alone cannot detect an edited catalogue file.
