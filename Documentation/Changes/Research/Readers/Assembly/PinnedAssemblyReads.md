# Pinned assembly reads

Run a single offline read with an unused output directory.

```sh
kit research --offline --root /path/to/KitPr94 solidworks --asset "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/ENSAMBLAJE DE SEGURO DE ARBOL DE LEVAS.SLDASM" --output /tmp/KitPinnedAssembly
```

The offline corpus runner also dispatches pinned assemblies. The document
retains complete mesh arrays. The receipt gives their element counts and
SHA-256 digests over compact sorted JSON, with separate assembly counts.
Assembly limits are 256 MiB per document and 192 MiB per receipt.
Component linkage, portable semantics and native acceptance remain unqualified.

At `217fc7d189` two independent CLI runs produced byte-identical documents
and receipts for five of six assemblies. Both refused the engine whose
[nested mate source is missing](../../../../Gotchas/Research/Offline/PinnedAssemblyMateSources.md).
