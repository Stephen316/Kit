# Saved part XML parsing and runtime dependencies

Candidate `c35ebf0ff8729b39bed01f18e94d5dea46b4c10b` failed [dlint](https://github.com/TryUniCAD/Kit/actions/runs/46795443691/job/143168973432) on the saved-index parser and information-member serializer imports. The native queue remains required; no scan rule, exception or acceptance gate is changed.

The saved-index parser now uses `defusedxml` with DTDs, entities and external references forbidden. Its existing UTF-8, one MiB, declaration and typed-tree equality checks remain. Serialization uses the library's documented ElementTree serializer alias, preserving the original byte dialect. The type stub records the actual public serializer and parse-error exports.

The SDK declares `defusedxml==0.7.1` as a runtime dependency so wheel users receive the parser without developer tools. No locked package version changes. The public saved-part API and supported source scope remain unchanged.

Separate baseline and hardened SDK processes produced identical 21,513-byte archives and all 31 archive members matched. The output SHA-256 remains `ea9c5c376f5288f19dd7c81e9f6903b02a0b4d0c2af31a57ff410bbf3cab5ea3`, and the disclosed source remains unchanged. A clean wheel installation with only the SDK and its XML runtime dependency reproduced that digest and passed strict full and design-only readback. The [verification receipt](SavedPartXmlSafety.json) binds the comparison and changed sources.

The existing saved-part and support-write processes and eight new fresh-process controls cover entity declarations, external references, malformed XML and oversized feature and keyword indices. The controls retain the original native source and verify refusal before any destination or staging directory is published. They run through the existing complete-suite planner, shards and report. All 22 public SDK process cases passed in 11.98 seconds. A successful identically repacked control also verifies that the unsafe-index refusals are not generic envelope failures. The unchanged full production dlint command, Black, steering, Mypy, Pyright and the locked dependency check pass; current-head hosted checks, review and native queue acceptance remain required. These checks do not establish new native CAD acceptance.

See the [XML runtime dependency gotcha](../../../../Gotchas/Conversion/Solidworks/Archive/Xml/XmlFacadeRuntimeDependency.md).
