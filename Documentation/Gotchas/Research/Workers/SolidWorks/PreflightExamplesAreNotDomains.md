# SOLIDWORKS API examples do not define every legal argument

An argument that differs from every example can still be valid. Selection names and marks depend on the selected object and consuming operation; sheet and boundary feature dimensions and boolean options depend on the requested feature. The API parameter descriptions and enum definitions provide the applicable meaning and domains, while examples illustrate only particular uses.

The boundary builder previously passed `-1` for `InsertNetBlend2`'s `ThinSolidType` even though the reflected `swThinWallType_e` values are 0 through 3. Use a valid enum value even when the thin feature option is false. Offline preflight and compilation do not establish native feature acceptance. See the [warning triage](../../../../Reference/Research/SolidWorksPreflightWarningTriage.md).
