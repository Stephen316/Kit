# A reader stack can require excluded parent implementation

## Expectation

A green child PR could appear ready to merge after excluding its open parent from the requested merge batch.

## Observed behavior

At main `948436f2aa440e18642270d7c9935efb7c2af7a1`, #340 depends on four inherited modules absent from its own 63-file delta: `BodyNames/ReadBodyTree.py`, `ReadBodyLoop.py`, `ReadBodyAttrs.py` and `BodyTree.py`. They originate in commit `b7180a83652da829b9d2ab83a2650fe98f2d199c` through #121. Its `ReadXmtShapeMut` also needs the inherited fifth `ValueReader` argument to `ReadXmtArrayMut`; main accepts four arguments.

The #340 head has 1,753 parent commits absent from main through #121. Retargeting that head would compare 9,977 files rather than the intended 63-file child delta. #343 and #345 inherit this boundary through #340.

## Workaround

Keep these children out of the queue while #121 is excluded. A separately reviewed main-based delivery would need the bounded child changes and explicit reader prerequisites, with fresh integration verification. Do not silently include the full excluded parent, replace published history or treat green checks against the parent as main acceptance. This audit inspected source and Git dependencies only; it establishes no native CAD acceptance.
