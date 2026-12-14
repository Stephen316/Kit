# Sparse exclusions can hide required documentation

A global sparse exclusion for data or corpus can also match capitalized Data and Corpus documentation directories under Windows Git. The checkout materialization gate then correctly rejects missing required documentation even though Git reports a successful sparse checkout.

Exclude the known research artifact roots instead of applying basename exclusions across the whole repository. Preserve every required SDK and documentation file. The source tool still enforces its separate denied-path policy before exposing content.

The full candidate process regression found the omitted Geometry, Serialization and offset-refusal documentation. The CLI fixture now includes capitalized Data and Corpus paths and requires them after materialization. Failed checkout artifacts remain preserved.
