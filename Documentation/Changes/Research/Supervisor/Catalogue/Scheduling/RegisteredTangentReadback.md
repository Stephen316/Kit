# Register the measured fillet tangent switch

After [switch readback](TangentSwitchReadback.md), add a top-level
`tangent` object to the supervisor configuration with absolute paths
`receipt` (SwitchComparison.json), `root` (clean comparison checkout)
and `reader` (clean SDK checkout). Pin the receipt bytes with `sha256`,
the comparison runner with `revision` and the SDK with `reader_revision`.
Keep the matching guard snapshot. Enable `registry` and set
`challenge_reports` to the directory containing the capture folders.

The supervisor registers switch/fillet-constant after checking the evidence
and disjoint control roster. Each projected switch is checked against its
own native reopen. The retained registry command also applies the rule
across the original fillet cases. A bad receipt withdraws the registry.
This covers one operation flag in research only.

On ec408f5e78 the supervisor read all four native archives with zero holds
on build 34.4.1. Three were off and one was on. Repeating the launch reused
the readback receipt. Replacing the receipt pin with zeros in the isolated
configuration withdrew the registry and held the projections.
