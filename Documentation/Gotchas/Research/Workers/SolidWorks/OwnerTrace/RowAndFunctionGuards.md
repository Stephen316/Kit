# Guard owner-trace rows and function lookups

## Expectation

Rows contain key-value pairs, and an imported call may have no defined Ghidra function.

## Actual behavior

CodeQL reported that an odd row argument count could index beyond the argument array and that the empty-name path could dereference a missing function. The original scan is [the Java analysis job](https://github.com/TryUniCAD/Kit/actions/runs/49431124478/job/152156865161).

## Workaround

Reject odd argument counts before building a row and check the function explicitly before reading its name. Rebind the private configuration to the changed source; keep historical receipts attached to their original source hashes. A current-head analyzer run and a fresh Ghidra process run remain separate evidence.
