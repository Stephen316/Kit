# Constrained sketch fillet action

A sketch fillet on constrained geometry can trigger an interactive choice or delete existing geometry if the constrained-corner action is chosen incorrectly. The native enumeration defines action 0 as a prompt, 1 as keeping geometry by adding a virtual intersection, 2 as deleting geometry, and 3 as stopping. The qualification builder explicitly requests action 1 and measures the reopened dimensions and geometry; it does not rely on an interactive choice. Native solver behavior still needs capture verification.

See the [constrained-corner action enumeration](https://help.solidworks.com/2024/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swConstrainedCornerAction_e.html).
