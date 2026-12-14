# Sparse native checkout can prevent offline decoding

A native checkpoint can be valid while its separate decoder fails before opening any archive. The public document fingerprint requires the tracked `pyproject.toml` and `uv.lock` alongside the SDK. A sparse native runtime that excludes these files fails in `DecodeCache` construction with `FileNotFoundError`; repeated unchanged attempts cannot fix it.

Materialize those exact files from the runtime's already pinned Git revision before admitting decoder work. Verify the checkout remains clean and record the file hashes and restored source fingerprint. Preserve failed attempts. Use the existing sealed failure-replay pipeline for affected failed decoder jobs; do not recapture completed native controls or reset exhausted job histories.

The local native cohort exposed this boundary on 2026-12-09. Its first twelve decoder jobs failed before decoding. Exact tracked metadata was restored and decoder-only recovery was admitted with the existing capture seal contract, preserving the original native jobs and receipts. This recovery is operational evidence, not format acceptance.
