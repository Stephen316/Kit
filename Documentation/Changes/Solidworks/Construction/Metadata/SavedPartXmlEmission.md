# Saved part XML emission

The saved-part metadata writer emits typed element nodes directly, without
XMLGenerator or AttributesImpl imports. It retains declaration spelling, CRLF
framing, insertion-ordered attributes, XML text escaping, adaptive attribute
quotes, scalar whitespace references and compact empty-element spelling.
Tails remain ignored as in the previous writer. No parsing or writer scope
was added. The display-list archive name now reuses the container constant.

Candidate f44f03f19b30c696795a4d2da5b0d956401e498b failed Bandit B406 and
the duplicate archive-name policy. The existing public SDK/readback/refusal
process and archive-name ownership check now pass: two cases in 7.50 seconds.
An actual disclosed saved-part write compared all seven metadata emissions
against the previous implementation across both declarations, both empty-tag
modes and extra quote, whitespace and Unicode controls: all 56 byte comparisons
matched. The [receipt](SavedPartXmlEmission.json) binds the source and output.
Black, steering, Mypy, Pyright and the unchanged queue Bandit policy pass.
Current-head remote CI and native queue acceptance remain pending. These checks
do not establish new native CAD qualification; existing native evidence retains
its original measured scope.

See [XML byte framing](../../../../Gotchas/Conversion/Solidworks/Archive/Xml/XmlEmitterFormatting.md).
