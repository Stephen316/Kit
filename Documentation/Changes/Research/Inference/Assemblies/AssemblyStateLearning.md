# Assembly fixation discovery

Run the working SOLIDWORKS command with learning enabled on a strict assembly. A source-consistent placement audit produces AssemblyStateCases.json and AssemblyStatePlan.json once per run. Use the case file as the discovery override for the existing authoring controller. It budgets two pinned parts and two assembly controls. Actual capture requires the existing fresh-process owner and allowance.

The new assembly-component-state case moves the two pinned parts into position, fixes the first, changes the second between floating and fixed, restores it, and measures the saved state on reopen. Controls use -80 and 50 mm placements with opposite initial states. These are discovery experiments. The original draft seed geometry and full catalogue qualification remain outstanding.

After accepted capture, the decoder compares stable bits between two baseline saves and the edited save in aligned configuration streams. AuthorOutcome intersects candidates across placements. Different stream lengths and oversized streams are skipped. No bit is promoted without typed ownership and separate qualification.

The outside assembly generated four planned samples and retained its missing component hold. The installed interop compiled both controls offline. Synthetic measurements rejected state changes at baseline, edit, restore and reopen. A repeated real archive presented as a changed state was held. Seven controller, registry and face-edit process checks passed. Native fixation capture and the positive bit comparison remain unverified.

Working runs also consume [tangent comparisons](../Offsets/WorkingTangentComparison.md) and [hole support qualification](../../Holes/WorkingHoleSupportCycle.md). The tangent replay awaits three sealed controls. The hole support cycle stayed disabled without a configured owner.
