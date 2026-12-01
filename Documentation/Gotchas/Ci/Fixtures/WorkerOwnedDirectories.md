# SDK workers must own their writable fixture directories

Candidate 05cd38960177f938ab995d0a3156f3b271f8c873 reported 58 CodeQL
path-injection findings. Every source flow began at argv in one of three SDK
fixture workers. Passing a pytest temporary path through argv still exposes an
unvalidated writable-directory entry point in a standalone worker. Each worker
now creates and cleans up its own TemporaryDirectory around the complete SDK
scenario. Parent cases only check process success and never consume the child
files. Retain all child assertions and independent CLI cases; do not suppress
the security query or alter production path semantics.
