# An installed dependency does not guarantee offline registry resolution

The host environment contained the SDK's XML dependency, yet a separate `uv pip install --offline` of the built SDK wheel could not resolve it on hosted runners. Installed files and cached package artifacts do not guarantee that the resolver also has the registry metadata required for a new installation. A warm developer cache hid this setup failure.

Allow dependency resolution while preparing the isolated wheel installation and test that preparation with a deliberately empty cache. Continue blocking network and external hooks in the SDK execution process. Keep exact runtime metadata and payload assertions. See the [hosted failure and repair](../../../Changes/Packaging/WheelColdCacheVerification.md).
