# Duplicate artifacts can still wait for disk synchronization

## Expectation

A content-addressed write of already stored bytes can appear to be a cheap cache hit.
A small decoder working set can therefore appear to imply a small execution cost.

## Actual behavior

The previous artifact intake wrote, flushed and synchronized a disposable temporary file before discovering the existing target during publication.
Failure-cache records, repeated source bytes and repeated failure details use this path.
An isolated replay of two sealed eight-archive extrusion bundles showed persistence waits beyond the catalogue decoder's default 300-second budget.
The corresponding uncached worker replays took 35.162 and 20.432 seconds under profiling.
These are separate experiments, not measurements of the original live process stacks.
They do not establish CPU contention or an input-size deadline rule.

[Microsoft documents](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-flushfilebuffers) that frequent buffer flushes can be inefficient with many separate writes.
The observed times remain specific to the measured host and workload.

## Resolution and investigation

On Windows, reuse an existing artifact only after hashing and verifying its complete stored contents.
File intake must also finish reading the bounded source and checking its size.
Retain synchronization before publication for every new artifact.
Retain the POSIX directory synchronization path, including concurrent publication handling.
Do not treat existence, a digest-shaped filename or a cache hit as an integrity check.

Measure preparation, source pinning, public reader execution, cache persistence and result publication separately.
Report wall time and CPU time together.
Profile copied sealed inputs in an independent output directory and keep qualification unchanged.
Do not increase a fixed timeout or alter an active run from a timing correlation.

See the [change and measured limits](../../../Changes/Research/Controller/VerifiedArtifactReuse.md) and its linked evidence.
