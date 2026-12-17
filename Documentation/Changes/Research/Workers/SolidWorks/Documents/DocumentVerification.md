# Verify assembly and drawing document observations

Run `python re/automation/CaptureTools/Catalogue/SolidWorks/CheckDocumentContract.py`
from the repository root. Document checks compare resolved source pins,
component positions or drawing sheet and view properties, every compiled
edit and restoration, and the complete named archive reopen roster.
Drawing model edits require three unambiguous view instances.

The offline check exercised four assembly and seven drawing archive entries,
sixteen observation refusals and four prerequisite refusals. The five-case
batch passed installed-interop compilation and configuration preflight.
All 22 existing default part recipes compiled to unchanged canonical bytes.
Input files and observations in this check are synthetic. No live save,
edit, reopen or application acceptance is established.

At 6f389c71c070acbba21db8edd89a72ab0acbe4b6 the native batch preflight
also rejected a modified synthetic prerequisite before activation. The
source compilation and process checks used no live vendor session.
