# Modern fillets keep the radius in the radius list

The legacy radius display pointer at `Fillet_c.f830` is null in the retained modern constant fillets. The native first-radius getter instead follows the first element in `f868` to its radial display and live model dimension. A search at the legacy member or a detached display value can miss the authored radius.

Check the one-item modern list and its exact radius object before reading the live length parameter. Keep its saved display cache separate. [Typed radius and retained reopen comparisons](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/Fillets/FilletOwnedRadius.md).
