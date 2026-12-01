# Measure Fusion stock intrinsic color propagation

An independently authored Fusion 2706.1.17 control inherited its
copied material's stock appearance. Authoring, reopen and rebuild
reported MaterialAppearanceSource. The active body and intrinsic
appearance exposed the same native ID. Their stock finish values
matched four independent earlier controls.

The owned ColorProperty edit changed the active body to opaque
magenta and changed its source to BodyAppearanceSource. The
intrinsic appearance retained its stock effective and property
colors. The native IDs still appeared equal. The probe refused
before saving or reopening an edited or restored control. The
strict SDK reread the unedited baseline and distinguished the
body and intrinsic typed assets. This control supplied no candidate
and establishes no public material equivalence.

[Control request, saved baseline and separate native observations](../../../../../re/Fusion/LocalOracle/CircularSpanLifecycle/IntrinsicStockColorPropagationRefusal.json)
