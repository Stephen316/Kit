# Windows Git show can reject a long object path

## Expectation

`git show REVISION:path` reads a tracked blob even when its path is long.

## Actual behavior

On the Windows checkout used for PR #600, `git show` reported `Filename too long` for retained research evidence although `git ls-tree` listed the path and `git cat-file -s` could read its object. Treating the `git show` failure as a missing file falsely reported ten absent evidence records.

## Workaround

Read the exact revision and path with `git cat-file blob REVISION:path`, then hash the returned bytes. All 188 entries in the retained source audit matched their recorded hashes with this method. Do not shorten or rewrite historical evidence paths merely to make a local inspection command succeed.
