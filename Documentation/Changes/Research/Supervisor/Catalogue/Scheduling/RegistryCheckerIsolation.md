# Registry checker isolation

The registry owner records unexpected verification exceptions as case rejections
with tracebacks. A capture infrastructure exception rejects the affected batch
with its stage and traceback after the owner rechecks its admission boundary.
Desktop groups isolate classified capture failures. Unconfirmed owned cleanup
still stops the owner. Existing checkpoint rejection messages remain compatible.

A Windows smoke run used a temporary registry and simulated native boundaries.
An injected checker exception rejected one case while its sibling reported. An
injected worker startup failure rejected both cases in the next batch; a later
batch ran. Checkpoint verification retained the checker traceback. No SOLIDWORKS
process was started. This does not establish native capture acceptance.
