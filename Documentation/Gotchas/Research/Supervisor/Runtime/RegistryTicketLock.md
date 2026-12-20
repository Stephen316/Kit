# Historical ticket discovery can block learning

A registry owner can stay alive with unchanged counts after a void. During
batch `b77d8d7d852119b0` recovery the owner was reading historical configured
cases inside ticket discovery while the learner waited to publish its result.
Check the batch void record and owner stack before diagnosing a native hang.

Publish capturing summaries outside ticket discovery, release the result lock
before scanning, and reuse unchanged recipe labels. A summary can now advance
before its ticket index. Use the terminal index for a settled inventory.
