# Circular loft qualification

The SOLIDWORKS qualification catalogue accepts the written `loft-thin` and `loft-centerline` baselines. Both use the specified two circular profiles; the thin route requests a one millimetre outward wall and the centerline route selects a separate three dimensional axial line. Reopened readings include the profile and centerline identities, native loft controls, face types and circular boundary geometry.

The independent checker requires the exact source circles and centerline, wall controls, expected cylindrical or conical faces, concentric boundary circles, bounds, centroid and analytic volume. The implementation is research capture infrastructure and does not establish production CAD acceptance.

Verification: both cases compiled in fresh processes against installed interop without launching SOLIDWORKS. The combined source also compiled with the locally installed older interop. Synthetic receipt process checks accepted the expected evidence and rejected modified volume, boundary radius, source identities and wall or centerline controls. Native creation, wall direction, selection, interface behavior and reopening remain unverified; mismatches fail qualification.
