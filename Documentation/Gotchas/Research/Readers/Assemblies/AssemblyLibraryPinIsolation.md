# Isolate library pin failures by definition

A single mismatched library digest originally stopped discovery of other
components. In working mode record the affected definition as held and
continue independent matches. Keep strict paired challenge mode fail-closed.
For the retained assembly a changed pin for definition 5 left definition 8
available for decoding. See [component libraries](../../../Changes/Research/Inference/WorkingComponentLibraries.md).
