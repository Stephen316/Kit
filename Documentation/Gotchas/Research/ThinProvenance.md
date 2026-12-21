# A thin extrusion can have only typed object provenance

The strict reader's thin baseline has one `typed-archive-object` span
starting at 9275. The native feature payload starts at 9294. Searching
for a `feature-record` span alone fails after the parent has resolved.

For [thin ancestry](../../Changes/Research/ThinOrigin.md) match the single
typed span against the actual start and end of the completed object in
the resolved stream. Do not substitute the payload offset or infer an
extent from the following feature.
