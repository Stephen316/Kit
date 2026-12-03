# CycloneDX updates can remove deprecated output options

The expected behavior was that a locked scanner update would preserve runtime manifest generation.
CycloneDX 9 removed `--outfile`, so CycloneDX SBOM and Grype both exited during argument parsing on [candidate 443e686](https://github.com/TryUniCAD/Kit/actions/runs/47071975064/job/144134096451).
Green PR checks had not exercised that command.

Use the supported `--output-file` option and invoke the shared runtime manifest script from both queue consumers and the PR process smoke check.
Keep schema validation and all vulnerability scanners enabled.
See the [upstream change](https://github.com/CycloneDX/cyclonedx-python/blob/main/CHANGELOG.md) and [repository repair](../../../Changes/Ci/Security/CycloneDxQueueCompatibility.md).
