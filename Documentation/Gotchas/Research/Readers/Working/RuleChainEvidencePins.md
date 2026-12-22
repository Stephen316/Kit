# Retained rule evaluation pins and archived sources

The committed extrusion evaluations record the harness and gap-ranking hashes
used for their original run. Those hashes do not match the later checkout, even
though a fresh replay produces the same 213 held and four excluded observations.
Do not update a historical pin just to admit the old evaluation: rerun the
producer and retain the new evaluation, or keep the gate result held.

Supplemental midplane controls are members of a retained tar archive, not
ordinary loose files. The rule chain names these as `tar:ARCHIVE!MEMBER` and
hashes the member bytes without extracting them. This path syntax does not by
itself prove scientific independence or native acceptance. See the
[rule gate contract](../../../../Changes/Research/Working/RulePromotionGate.md).
