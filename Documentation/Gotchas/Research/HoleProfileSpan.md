# Simple hole timeline boundaries split a graph object

The first feature after the seed can be a hole whose profile is a child.
On the exposed hole-depth-qualification baseline, the typed root covers
[15057, 25728). The timeline assigns the cut [15075, 15137) and the
profile [15137, 25732). The typed profile itself covers [15135, 22701).
Requiring the entire hole to fit in the short cut span loses the support.
Treating the profile span as a complete profile includes the end record.

Match the [typed hole prefix](../../Changes/Research/NestedHoleSupport.md)
to the cut, check the child against its own timeline record and keep the
outer graph boundary check. Offsets above are observations for one file.
