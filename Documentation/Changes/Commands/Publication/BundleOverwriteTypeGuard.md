# Preserve files and directories during bundle overwrite

The SDK and `kit convert --overwrite` check the requested bundle output and
all of its staged companions before moving existing entries. If a staged file
conflicts with a directory, the write reports `IsADirectoryError`. The opposite
conflict reports `NotADirectoryError`. The diagnostic names the conflicting path.
Choose another output directory if a companion name already belongs to an
unrelated file or directory.

The write checks the type of each existing entry again after moving it to
backup. This lets rollback restore a conflicting entry that appeared after the
initial check. A bundle still publishes its entries through separate filesystem
operations. The native CAD acceptance requirements are unchanged.

The process regression uses a generated Fusion rectangle and a registered test
bundle writer. Before this change, the command returned success and replaced
the nonempty `component.bin` directory with a 19-byte file. The regression checks
that the command now fails and preserves the source, prior output, and files
inside the companion directory. The registry integration also places a
directory at the companion path after preflight and checks that rollback
restores the directory and prior primary output. On Windows with CPython
3.14.6, all 18 selected registry and CLI integration cases passed, including
existing no-overwrite, partial backup, and destination symlink cases.

[Command-line guide](../../../Tasks/CommandLine.md) ·
[Bundle integration checks](../../../../tests/Convert/Registry/RegistryRaceTests.py)
