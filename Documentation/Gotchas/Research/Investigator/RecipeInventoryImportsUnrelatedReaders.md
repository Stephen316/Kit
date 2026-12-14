# Recipe inventory can import unrelated readers

Expected: inspecting a registered SOLIDWORKS recipe requires only its written recipe data and registered builder descriptor.

Observed: whole-spec validation imported executable routes for every format. In a sparse immutable controller, the scale recipe inspection pulled in an unrelated Fusion study reader and failed with a missing tracked Python module. The pending dispatch and its reservation survived, but the older controller treated the import failure as fatal.

Read-only recipe inventory now uses the same validated written-spec parser without executable-route imports. Plan generation keeps its existing route validation. Tool import errors are retained as recoverable dispatch errors. The actual failed dispatch was recovered after materializing the tracked Python-only dependency in its original immutable snapshot; the same reserved decision completed without another provider charge.
