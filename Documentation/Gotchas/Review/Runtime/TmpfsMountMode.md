# A new tmpfs mount point is root owned

Moving the review container's `--tmpfs` from `/tmp` to `/review` might seem to keep the same writable scratch space.
Docker copies the mode and ownership of an existing image directory onto the tmpfs.
`/tmp` in the image is `1777`, so the runner's unprivileged UID could write there.
`/review` does not exist in the image, so Docker creates a root owned `0755` mount and the UID gets `Permission denied`.
The suite container smoke caught this in [audit run 46203769142](https://github.com/TryUniCAD/Kit/actions/runs/46203769142): `touch: cannot touch '/review/Home': Permission denied`.

Pass the mode explicitly in the tmpfs options, for example `mode=1777`, and keep the smoke that writes `HOME` and `TMPDIR` under the production flags.
See [the repair](../../../Changes/Review/Runtime/ReviewRuntimeScanFindings.md).
