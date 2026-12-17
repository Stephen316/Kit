# SOLIDWORKS table presentation defaults are not table rows

The part configuration's table presentation walker can look like a table data
reader, but it consumes formatting defaults and returns no table instances,
rows, or configuration associations. Its caller uses it while walking saved
presentation details, not while projecting a table model.

Do not infer support for bills of materials, design tables, or drawing tables
from that walk. A separate table reader needs evidence for its actual owners and
rows. The [table walker](../../../../src/convert/adapters/solidworks/Config/Tables.py)
and its [presentation caller](../../../../src/convert/adapters/solidworks/Config/Presentation.py)
show the existing boundary; the [container format](../../../../src/convert/adapters/solidworks/Container/Format.py)
rejects drawing content.
