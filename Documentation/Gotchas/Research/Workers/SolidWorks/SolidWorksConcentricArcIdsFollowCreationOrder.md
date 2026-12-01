# SOLIDWORKS concentric arc IDs follow creation order

In the two measured concentric sketches, the first authored circle
received segment ID [0,1] and the second received [1,2]. The same ID
therefore identified the outer circle in discovery and the inner circle
in the held-out sketch. In discovery, the initial dimension name
reported by each radial authoring call was also D1 before the owner gave
it a semantic name.

Use the actual circle radius and the display dimension's attached
segment within the same sketch to establish radial ownership across
independently authored files. Preserve missing attachments as unresolved
measurements.

[Measured native discovery and held-out traces](../../../../Changes/Research/Workers/SolidWorks/Verification/SolidWorksConcentricRadialOwnershipNativeWitness.md)
