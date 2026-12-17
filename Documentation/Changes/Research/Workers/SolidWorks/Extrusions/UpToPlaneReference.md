# Read the selected end plane of a SOLIDWORKS boss

`UpToPlaneEnd.Project(path, source_sha256, owner_id)` reads a provisional
end reference for a native feature ID in a generation-19000 part. The
first direction's typed surface reference identifies a local datum by
native ID. The decoder checks the saved geometry against that datum and
returns its name, ID, and byte provenance. Up-to-plane uses an absent
fixed depth. The strict input hash and owner scope are checked on each
call. Cases outside that scope return `held`.

## Offline verification

At `bb1e1120b21da7a519a49170641094755194e871`, 42 saves from six exclusively
training-owned and mutually disjoint native cases agreed with independent
SOLIDWORKS 34.4.1 reopen observations. Three cases were withheld from
rule derivation. The checks included three plane normals, inch display
units, and plane offsets of 30 and 40 mm. Selecting the blind seed
or changing the source hash returned a hold in all six cases.

The retained cases use the same selected plane ID and name. Independent
native controls that switch the selected plane and rename it are still
needed. No fields were published and native acceptance is unestablished.

See the [record layout and evidence](../../../../../../re/automation/InferenceGrid/Authoring/Independent/UpToPlaneEnd.md).
