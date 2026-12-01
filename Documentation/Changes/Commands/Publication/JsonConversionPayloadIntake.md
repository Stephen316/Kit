# Preserve retained payload evidence during JSON conversion

When SDK conversion reads Kit JSON with `include_brep=False` or
`include_tessellation=False`, it checks the complete source before applying
the requested view. If the filter would exclude a retained payload record,
the selected writer must be the built-in Kit JSON writer. Other writers
refuse before staging and name the excluded payload roles. The check covers
embedded assembly documents and records without embedded bytes.

A caller can still filter projected geometry, use `open_document` for
lightweight inspection, or export the filtered view with the built-in Kit
JSON writer. Default CLI and SDK conversion still read both geometry roles.

Before the change, fresh public SDK processes converted an authored rectangle
with one retained B-rep or tessellation record to Fusion. Disabling the matching
geometry flag hid the record and replaced an occupied destination with no
reported capability loss. Default CLI and SDK conversion refused those inputs.

The process coverage checks both roles, descriptor-only and nested records,
explicit and implicit writer selection, and a separately registered bundle
writer. It also checks clean authored publication, default refusal, filtered
inspection, and filtered Kit JSON export with and without projected geometry.
The selected Windows process and compatibility suite ran 21 cases on Python
3.14.6. Vendor acceptance is outside the scope of these checks.

[SDK conversion guide](../../../Tasks/ConvertDocument.md) ·
[Process coverage](../../../../tests/Convert/Api/JsonIntake/JsonIntakeTests.py)
