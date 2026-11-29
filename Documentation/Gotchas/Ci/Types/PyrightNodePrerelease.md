# Pyright bootstrap selects an unsupported Node prerelease

Local Pyright normally bootstraps Node when no Node executable is installed.
The observed bootstrap selected `27.0.0-alpha.0.2.0`.
The pinned nodeenv parser raised `ValueError` while parsing the prerelease version, before Pyright analyzed any source.

Use an already provisioned stable Node runtime.
The hosted CI runner supplies Node independently and remains the required validation path when local bootstrap is unavailable.
Do not report this bootstrap failure as a clean type analysis or change the type-checking rules to bypass it.
