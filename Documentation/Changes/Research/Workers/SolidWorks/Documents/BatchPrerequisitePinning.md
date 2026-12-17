# Batch prerequisite pinning

Pass existing native saves via the PrerequisiteFiles mapping in PrepareBatch
or RunSolidBatch. Each (recipe, case identity) pair must resolve to an absolute
source with matching configuration and receipt. The batch pins content hashes
and orders prerequisites first. See the [earlier output requirement](../../../../../Gotchas/Research/Workers/SolidWorks/Documents/BatchPrerequisitePinningNeedsEarlierOutput.md).

The real compiler and verifier checked three synthetic prerequisites and two
document fixtures. Missing, swapped and tampered inputs were rejected. These
fixtures exercise file identity only and do not establish native validity.
