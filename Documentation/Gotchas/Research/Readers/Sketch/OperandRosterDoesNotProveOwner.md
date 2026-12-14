# A numeric operand pair does not prove its sketch owner

Expectation: every point returned for a sketch relation belongs to that sketch's
point roster, and equal ID pairs identify the same local point.

Actual: newly measured retained P03 inventories include one relation point
operand absent from its local roster. Ten operands have matching local numeric
pairs, but those pairs do not independently identify their owners. The collector
records `GetEntities` plus opaque sketch references. It does not record a direct
owner comparison or `GetDefinitionEntities`. Existing P04 evidence separately
shows that current proxy and definition operands can belong to different sketches.

Workaround: preserve outside-roster operands and treat matching pairs as
candidates. Add a separately admitted direct owner/current/definition probe.
Never join across sketches by pair, coordinates, list position or token bytes.
The [measured findings and next probe](../../../../../re/automation/Acceptance/SketchCorrelation/Findings.md)
keep archive correspondence unqualified.
