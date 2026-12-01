# Public credential slot names can trigger secret heuristics

Expectation: credential slot identifiers are public metadata and can be written to workflow output. Actual behavior: CodeQL classified a variable named `SecretName` as sensitive storage, and classified its allowlist membership test as a timing-sensitive comparison.

Use a public `SlotName` and validate its complete supported grammar. Keep the actual credential contents on standard input when persisting them. Do not suppress the scanner. [Failed candidate evidence](https://github.com/TryUniCAD/Kit/actions/runs/46471019762/job/142033712748).
