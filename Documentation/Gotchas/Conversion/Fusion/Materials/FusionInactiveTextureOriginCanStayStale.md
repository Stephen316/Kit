# Fusion can retain an inactive texture origin after restoration

An inactive wood mapping created during a circular-span edit can have its origin at the edited body's midpoint. In retained cyan and red driver restore saves, the updated mapping boxes match one another but the origin can still be the previous state's midpoint. The live appearance remains texture-free.

Use the body and layer relationships to check that the inactive mapping is structurally coherent. Keep its saved bounds and origin explicit. Confirm cap geometry and actual placement against the separate driver, plane, rim and seam observations. [Saved mapping verification](../../../../Changes/Fusion/Adapter/NativeEvidence/FusionDirectSavedAppearanceMappings.md)