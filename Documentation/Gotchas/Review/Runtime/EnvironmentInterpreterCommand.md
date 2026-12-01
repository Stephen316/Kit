# Environment-selected interpreter commands

An executable path from KIT_BUNDLE_PYTHON looked convenient for pinned process
fixtures, but CodeQL treated seven uses as command injection. Fixed platform
command names with the pinned interpreter directory first on PATH preserve the
Python process boundary without an environment-selected executable name.

Candidate `4d05e79b593c93d4eb207806e9506bccf59c974e`, merge-queue run
46661699490, records the findings. Fresh security and process results are pending.
