# Verified cache replacement

A cache entry can be replaced after its contents pass the Git object identity check. Copying the cache path afterward can therefore put different bytes into the source bundle.

Read the cache through an opened non-symlink regular-file descriptor, verify its Git object identity, and write the bundle from those verified bytes. Keep the reader's SHA-256 and length checks. The collector's private output directory and the reader's read-only mount must also protect parent directories from concurrent replacement.
