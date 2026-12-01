# An incomplete Git pack can fill the system drive

A linked worktree on a larger drive still writes fetched objects to the common
Git object database. During [reader and writer verification](https://github.com/TryUniCAD/Kit/pull/437), an unfiltered fetch of one exact commit wrote a 577,961,983-byte incomplete pack to the common database on C:. The fetch failed with `No space left on device` and left a read-only temporary pack. Windows process launches and one SDK evidence export also failed while the drive was full.

Check the common Git directory and its free space before fetching a commit.
Use an independent repository on the larger drive if the existing object store lacks space. A linked checkout on that drive shares the original store.
After a failed fetch, determine whether the attempt left a temporary pack.
This run recovered space by removing only the incomplete pack attributed to the failed operation after verifying its exact path, size, timestamp, file attributes, and the absence of an active Git process. Completed packs and refs remained intact.
