# File-only property manager

The rectangle and circle sketch controls have a concrete file property
container but no cut-list container. The solid controls instead have an
explicit empty cut-list container. The strict property manager rejects the
missing owner. Preserve its diagnostic and report only verified file and
configuration scopes when the typed graph is fully consumed, the file
container is empty and the XML checks agree. Never create an empty cut-list
owner for an absent pointer.

The four-part [working reader check](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/WorkingOwnerTransfer.md)
kept both representations distinct.
