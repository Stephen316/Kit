# Trust export uses its process directory

The runtime trust exporter stopped accepting an argument-selected output path during its security repair.
The existing TLS process check still supplied that argument, so audit [46208802809](https://github.com/TryUniCAD/Kit/actions/runs/46208802809/job/141180222602) rejected the check before export.

The exporter now writes only `ca-certificates.crt` in its process directory and rejects all arguments before writing.
The image chooses `/etc/ssl/certs` as that directory during its build.
The TLS process check uses a temporary directory, loads the actual exported authorities and verifies an HTTPS handshake.
Its rejection case verifies that an argument creates neither the fixed output nor an alternate file.
