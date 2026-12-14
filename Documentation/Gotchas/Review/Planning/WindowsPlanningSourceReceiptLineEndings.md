# Windows planning source receipt line endings

The planning generator hashes the source file bytes in the working tree.
On Windows, a default text write can store CRLF even when Git stores the
same text as LF. Regeneration and the local freshness check can both pass
against those working bytes. The hosted review then cannot reconstruct the
generated planning views from the committed source hashes.

Write changed planning inputs in UTF-8 with LF newlines before running the
generator. Compare the manifest source hashes against the Git blob bytes
after staging. Confirm generated reconstruction through the existing review
compatibility check.

The [failed hosted job](https://github.com/TryUniCAD/Kit/actions/runs/47452737223/job/145458398240)
reproduced this failure on PR #481. Both the changed task links and the
automation register held CRLF in the Windows checkout and LF in Git.
