# Small source pages repeat cached model context

Expectation: source delivery cost scales only with the changed source bytes. Actual behavior: every model tool round trip also carries the prior conversation, including the cacheable policy prefix and previous source pages. A review with 45 on-demand read receipts accumulated 15.4 million cached input tokens and reached the $1 guard without approval.

Use larger bounded source pages within the runtime tool-output allowance. Continue to record every exact byte range and require complete gap-free coverage. Do not truncate source, trust hashes alone, or bypass the spending guard. [Observed run](https://github.com/TryUniCAD/Kit/actions/runs/46488308632).

The pinned-client fixture constructs its own execution arguments. Increasing the reader page size without setting the fixture's tool-output allowance leaves the client's default truncation active even though production has the larger allowance. Keep both argument paths aligned and retain the exact byte comparison; [candidate 78c5fb3f8](https://github.com/TryUniCAD/Kit/actions/runs/46491883713/job/142107481766) exposed this mismatch.
