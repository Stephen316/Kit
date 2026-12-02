# Degree symbol dimension classification

The saved keyword reader recognizes the actual Unicode degree sign when classifying a numeric dimension. A declaration such as `90°` retains angle semantics instead of becoming a length. Text containing `deg` and legacy text that still contains the degree sign retain their existing handling.

The rejected queue candidate `683897d6c23ddede7cd0c18571d29a561c768332` exposed the corrupted degree-sign literal through the unchanged public research CLI assertions. Its P05 `angle_deg` declaration was classified as a length, preventing the measured Revolution owner comparison. The same defect misclassified the turbine's `32.73°` parameter and prevented its independently checked angle-reader replay.

The deterministic research pipeline remains responsible for paired measurements, source digests, ownership and replay evidence. Both unchanged CLI cases pass at `16cdba64d08e0894fe6c437dcff841c8e4c0674d` in 35.65 seconds; no assertions or native measurement receipts have been relaxed. This change does not establish new native CAD acceptance.
