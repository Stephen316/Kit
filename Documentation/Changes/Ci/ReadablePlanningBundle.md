# Readable planning board bundle

The pinned esbuild build now retains readable production JavaScript and CSS
instead of minifying them. React remains bundled locally, production mode and
license notices remain, and the board needs no new network dependency. Assets
and BundleManifest are rebuilt from source; generated files are not edited.

Candidate bc32a05b33b74004651b2104b993580f9994c944 reported 71 CodeQL quality
warnings in the minified board. Readable output removes identifier reuse and
implicit statement formatting from that analysis boundary. Scanner configuration
is unchanged. Locked installation and asset generation pass locally; clearance
of those findings and native queue acceptance remain pending remotely. The
readable bundle is larger than the previous minified asset.
