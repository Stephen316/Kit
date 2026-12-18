# A scope hold can precede the controller activity check

The capture guard checks the feature hold before it checks active
controller attempts. A P04 request can therefore report the scope hold
without reporting controller activity.

The [offline case evaluator](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/DisjointCutAdmission.md)
reads controller activity separately for diagnosis. Run37 held two
disjoint P04 cases even though no controller attempt was active.
The original guard still decides owner admission.
