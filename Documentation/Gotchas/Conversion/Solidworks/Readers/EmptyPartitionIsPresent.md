# Check for partition members before deriving geometry

An empty list of Parasolid payloads can look like a cache-free part. An
existing partition stream with an empty value or unknown data produces the same
empty list. A separate ghost partition can also contain authoritative state.

Check the archive member directory before deriving geometry from the feature
history. Keep the existing refusal or retained payload when a partition is
present but cannot supply a portable solid.
