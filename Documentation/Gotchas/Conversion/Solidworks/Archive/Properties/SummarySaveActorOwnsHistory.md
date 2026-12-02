# Saved modifier differs from authored summary author

The ordinary SOLIDWORKS core property member carries `dc:lastModifiedBy` and
save timestamps even when the authored summary is empty. The author's
editable text belongs to `dc:creator`. The same native core clock names are
independently correlated with the ModelHeader save context in the P03 control
cohort.

Keep the fields as distinct source observations. The strict reader exposes the
measured ordinary save tuple only as provenance. The separate binary, XML,
configuration and writer qualifications still govern authored text.

[SDK scope](../../../../../Changes/Solidworks/Inspection/Properties/SolidworksSummarySaveProvenance.md)
