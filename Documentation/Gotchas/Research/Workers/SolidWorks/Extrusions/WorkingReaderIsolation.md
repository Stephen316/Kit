# Working reader isolation

The retained training checkout and working decoder can both export convert.
Changing the import path after training leaves the first checkout loaded.
Run validation in a new interpreter, check the working reader revision and
manifest, and verify the imported package location. Keep both planner pins
when replaying cross-revision capture plans. Identical plans alone cannot
authorize capture or prove native acceptance.

See the [mixed input run](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/GuardedWorkingCycle.md).
