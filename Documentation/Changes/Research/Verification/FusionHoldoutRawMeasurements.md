# Audit raw native measurements

The saved-cuboid holdout audit now reads body count, volume, material, density, mass and effective RGBA from each hash-bound raw stage receipt's `measurements.rebuilt` value.
The returned appearance-source fields also come from those raw receipts.
Narrative index summaries no longer supply measurement values used by the audit.
Metadata, helper, archive and strict SDK readback bindings retain their existing checks.

Use the existing `AuditHoldout.py` command with the retained evidence directory and independent digest arguments.
Missing raw measurements refuse rather than falling back to index summaries.

Verification uses the command boundary with hash-bound protocol fixtures and real archived CAD/JSON readback.
One valid protocol fixture passed; altered raw volume, mass and RGBA and missing raw body observations each refused despite unchanged valid narrative summaries.
These offline fixtures test the auditor and establish no new native Fusion acceptance.
Previously reported native audits require rerunning against their retained raw evidence before attributing the strengthened audit to them.
