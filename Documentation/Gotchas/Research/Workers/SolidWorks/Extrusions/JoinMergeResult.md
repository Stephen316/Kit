# Join operation and Merge Result

The generic `join` operation can refer to an extrusion authored with
Merge Result disabled. In the retained up-to-plane controls, the seed
and terminal extrusion both use the same generic operation. The seed
reports false and the terminal extrusion reports true on native reopen.
Read the exact owner's `moEndSpec_c.f128` member before reporting the
native flag. Body ownership and the result of a rebuild require separate
evidence.

See the [retained merge comparison](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/BossMergeResult.md).
