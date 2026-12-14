# Decoder failure does not invalidate completed native capture

Expected: a nonzero catalogue child exit means no usable native evidence exists.

Observed: catalogue exit 2 reports incomplete semantic coverage after native capture has completed.
Exit 1 can also retain authenticated verified cases beside downstream failures.
Treating only exit 0 as finished discards the evidence the investigator needs.

Record the child exit code and catalogue status separately.
Authenticate the plan, accepted capture receipts, archive roster, and independent native observations.
Import verified cases even when decoding remains unresolved.
Report complete, partial, and absent native evidence separately.
Refuse native recapture when all requested cases already have verified captures.
Resume only interrupted or incomplete native work.

The process regression uses the existing catalogue protocol fixture with child exit 2.
It checks failure grouping, restart, zero recaptures, and rejection of a tampered report.
It does not establish new native application acceptance.
