# Fusion CLI subprocesses need absolute checkout paths

The span integration tests start real CLI processes in temporary directories. A relative `PYTHONPATH` resolves inside the child directory, so an installed SDK can run instead of the checkout under test.

Build the child environment from the absolute checkout's `src` and `Cli` paths. Check the loaded module paths from a different working directory when diagnosing a source mismatch. [Span CLI process runner](../../../../../tests/Convert/Integration/Fusion/RunFusionCli.py)