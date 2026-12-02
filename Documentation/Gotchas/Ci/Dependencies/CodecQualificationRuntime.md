# Bare qualification images omit SDK runtime requirements

The codec-promotion host installs the SDK's dependencies, but each qualification probe runs in a separate Python image with source directories mounted read-only. Host installation does not make dependencies available inside that image. After the SDK added its hardened XML import, even an unrelated JSON reader probe failed before decoding because the bare image lacked `defusedxml`.

Build the image with hash-locked runtime requirements before starting probes. Keep the candidate's container network disabled and pass the built image's immutable ID. Installing dependencies inside the host virtual environment or retrying the unchanged bare image cannot repair this boundary. See the [rejected queue process](https://github.com/TryUniCAD/Kit/actions/runs/46800948226/job/143187123970) and [runtime image repair](../../../Changes/Ci/Testing/CodecRuntimeDependencies.md).
