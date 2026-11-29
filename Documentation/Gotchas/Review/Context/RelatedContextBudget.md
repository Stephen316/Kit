# Related-source metadata consumes input budget

An input accepted just below the context limit could exceed it when the related-source field was added afterward, even when that field contained no source text.
The final size check then failed preparation instead of producing an explicitly partial review.

Initialize the complete empty related-source field before admitting changed sources.
Calculate the later source-text allowance from the remaining encoded bytes.
The real context CLI process scenario uses Git blobs near the boundary and verifies bounded output, explicit omission and no invented execution deadline.
