# Extracted SOLIDWORKS help can omit enum pages

The local SOLIDWORKS help extract contains feature-manager members and the
`IFeature.GetTypeName2` table. It has no pages for `swFeatureNameID_e` or
`swSelectType_e`.

Generate the [registry census](../../../../re/automation/CaptureTools/FeatureCoverage.md)
with the extracted help and the matching SOLIDWORKS interop constants. The
census reads the enum symbols from the interop assembly and records a hash
of each reflected enum. A selection symbol can refer to geometry or a
selection state, so a selection value alone does not establish a feature type.
