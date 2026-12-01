# Snapshot evidence duplicates PR descriptions

ReadSnapshot retains the complete PR body for trusted revision and publication checks. Copying that evidence object wholesale into a bounded model prompt reintroduces the full body even when the separate description field was shortened. A valid large multibyte description can then exceed the prompt allowance. [Review evidence](https://github.com/TryUniCAD/Kit/pull/432#discussion_r4747876046).

Supply only the immutable identity fields to the scoped model. Preserve the full snapshot for the trusted host and keep the bounded description and its incomplete flag explicit. The large-description process case uses a realistic evidence body and a substantial trusted policy prefix; execution remains pending in the native queue suite.
