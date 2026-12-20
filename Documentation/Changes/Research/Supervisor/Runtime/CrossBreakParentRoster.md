# Cross-break source validation

The cross-break checker can accept a genuinely empty parent list when the
native selected face identifies the seed. It still requires a list of unique
nonempty names and requires the seed in every nonempty list. Face equality
must be the integer 1. The ordinary sheet geometry, suppression and feature
health checks remain in force.

The baseline from batch `33977720fe4613ea` passed that source check. Eleven
malformed or inconsistent roster and identity mutations failed through the
offline SolidWorks reading checker. The unmodified full capture still fails
the sheet tree check on reopen. A passing baseline alone gives no acceptance.
