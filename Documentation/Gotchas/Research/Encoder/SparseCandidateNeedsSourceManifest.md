# Sparse native candidates need the source manifest

Expected: retaining the pinned source part with `src`, automation and tooling is enough for native candidate preparation.

Actual: `DesktopBatch.source_plan` also verifies the source sibling `manifest.json` against Git and its candidate hash. The first automatic candidate had the correct immutable part but source preparation failed before native launch because that manifest was outside its sparse closure.

Deployment now validates the tracked manifest and retains it with the source. An existing clean candidate can populate the exact tracked file through `git sparse-checkout add /path/to/manifest.json`, which inherits the initialized non-cone mode; `add` does not accept `--no-cone`. This changes populated paths without changing its pinned revision.

The prepared candidate `b3718b7166beae44dce5a1cdd518ce6df2d9e557` then passed DesktopBatch import and source_plan, returning seven vertices and exact 9.73 mm cold regeneration. Evidence is retained in `D:/KitRuns/ReaderWriterAutomaticCandidatePreparation20261207C/Corpus.json`; no CAD process was launched. Native acceptance remains separate.
