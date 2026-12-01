# Preserve retained payload omissions across JSON reads and writes

A Kit JSON read that omits a retained B-rep or tessellation payload records the
excluded roles in `kit.filtered_payload_roles`. The filtered view remains
lightweight. An embedded document holds its own marker, so the information
remains available if you extract that document.

The built-in Kit JSON writer preserves the marker. Opening the saved view or
filtering out another role preserves the earlier omissions. The shared writer
registry refuses another target format when it finds the marker, including a
malformed marker. Reopen the original source with the affected geometry options
enabled to obtain a complete document. Projected geometry without omitted
retained payloads leaves no marker.

Before this change, the tested SDK returned a filtered view with no evidence of
the omitted record. A separate `write_document` call then published to Fusion
and replaced an occupied destination. The process cases cover both retained
roles, a Kit JSON export and reopen, embedded-document extraction, repeated
filters, invalid markers, and unchanged clean conversion. The selected
Windows suite passed 22 integration and compatibility cases on Python 3.14.6.
These checks cover Kit JSON input. Vendor application acceptance is separate.

[SDK conversion guide](../../../Tasks/ConvertDocument.md) ·
[Process coverage](../../../../tests/Convert/Api/JsonIntake/JsonIntakeTests.py)
