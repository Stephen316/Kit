# Release wheel dependency verification

The release smoke installs the built SDK wheel with its declared runtime requirements, then runs `uv pip check` before importing the public conversion entry point. This allows the pinned XML parser dependency to be installed in the empty release environment. The same script serves PR artifact verification and releases; no workflow configuration changes are required.

The source archive checks, version stamping, wheel and source-distribution builds, installed version comparison and public entry-point import remain required. This check verifies declared package requirements and imports, not native CAD acceptance or publication to PyPI.

At `fc3d893d72d6d191904653b151a6bbfa54af5d69`, the complete `.github/scripts/BuildRelease.sh` process passed in a disposable detached checkout with full Git history, uv 0.12.5 and CPython 3.11.15 on macOS. Both source archives passed integrity and research-exclusion checks. It built the wheel and source distribution at `0.1.0.695`, installed exactly `unicad-kit==0.1.0.695` and `defusedxml==0.7.1`, passed dependency consistency, loaded the public entry point and wrote the expected version output. `bash -n` also passed. Current-head hosted CI, review and merge-group acceptance remain required.

The prior PR-head [release process](https://github.com/TryUniCAD/Kit/actions/runs/46798356017/job/143178041630) failed because `--no-deps` omitted the declared XML parser. See the [release dependency gotcha](../../Gotchas/Packaging/ReleaseWheelRequirements.md).
