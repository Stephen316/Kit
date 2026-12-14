# Catalogue presets can block the desktop trial option parser

The saved SOLIDWORKS preset supplies a checkout, catalogue and output root.
The implicit-root shortcut previously appended catalogue options to explicit
desktop trial or retry arguments. The trusted programme then selected the
desktop command, whose parser refused the unrelated catalogue options.

Use the saved preset only for checkout selection when the arguments select
a desktop batch. Give the batch an explicit output directory, source and
part template. Use the normal catalogue shortcut or explicit programme
controls for catalogue work.

See [desktop preset routing](../../../../../Changes/Research/Encoder/Desktop/SolidworksDesktopPresetRouting.md).
