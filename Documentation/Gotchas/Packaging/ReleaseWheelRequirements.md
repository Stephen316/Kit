# Release smoke must install declared wheel requirements

A clean wheel installation normally resolves runtime requirements. The release script instead used `uv pip install --no-deps`, leaving only the SDK in its empty environment. Once the SDK declared its XML parser dependency, the public entry-point import failed with `ModuleNotFoundError: No module named 'defusedxml'` despite correct wheel metadata.

Install the built wheel with dependency resolution enabled and run `uv pip check` before the existing import and version checks. Exercise the complete release script in a disposable full-history checkout: manually installing a wheel with ordinary dependency resolution does not test the script's flags. See the [failed hosted process](https://github.com/TryUniCAD/Kit/actions/runs/46798356017/job/143178041630) and [verified repair](../../Changes/Packaging/ReleaseWheelDependencies.md).
