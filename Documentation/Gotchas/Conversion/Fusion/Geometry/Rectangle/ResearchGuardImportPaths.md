# Research verifier imports follow guard moves

The datum-prism verifier expected dimension and rectangle guards to remain
importable from ReadRectDims and ReadRectRules. PR #299 split those guards
into their own source modules and changed CheckDimLayout to require the
fixed-corner flag. The queue's sealed datum-state process failed at import.

Import the guards directly from their owning modules and pass False for
the datum verifier's ordinary centered caption mode. Keep the sealed process
output digest unchanged. The datum-state integration passed in 9.99 seconds
after this correction; no native application was invoked.

[Failed queue shard](https://github.com/TryUniCAD/Kit/actions/runs/46423733706/job/141866009300)
