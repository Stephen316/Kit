# API examples do not establish required argument values

The preflight can report a difference from an API example even when both values
have documented meanings. For example, `GetBodies2` accepts false to include
hidden bodies, and `GetDimension2` documents index 0 for the first dimension.
The local examples used true and 1 respectively, causing repeated warnings.

Use the parameter description and the intended selection or geometry to assess
the call. The [preflight domain rules](../../../../../Changes/Research/Automation/SolidWorksPreflightLiteralDomains.md)
suppress these specific comparisons while retaining other example warnings.
