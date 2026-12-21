# Terminal extrusion spans can start at the class tag

In the exposed midplane baseline the typed object starts at 11990, its
payload starts at 12009 and the object ends at 15023. The neutral timeline
starts the feature record at the class tag even though the feature data
starts after the tag and includes the stream suffix. Using the payload
offset for every feature loses the extrusion. Counting all provenance
spans as separate records also rejects valid scalar evidence.

The [origin comparison](../../Changes/Research/DatumFrames.md) checks
the actual schema-one class definition, final resolved root, exact typed
bounds and payload through the end of the fully traversed stream.
Preserve the unique feature record and check all subordinate spans.
Never apply a constant byte adjustment.
