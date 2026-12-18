# Boundary solid qualification

The SOLIDWORKS qualification catalogue accepts the written `boundary-boss` and `boundary-cut` baselines. Both use the same two reviewed square profiles as the corresponding loft controls, and the cut starts from the pinned block. Native boundary capture selects those profiles in direction one and records the reopened profile identities, direction counts and tangency settings.

The independent checker requires both exact source sketches, the expected planar faces and vertices, and the analytic volume, centroid and bounds. It rejects a second direction, a changed source or nondefault tangency. These research captures do not establish production CAD acceptance.

Verification: both boundary cases and the three existing loft cases compiled in fresh processes against installed interop without launching SOLIDWORKS. The combined sources also compiled with the locally installed older interop. Synthetic receipt process checks accepted the expected evidence and rejected modified volume, source, direction and tangency. Native creation, selection, interface behavior and reopening remain unverified; mismatches fail qualification.
