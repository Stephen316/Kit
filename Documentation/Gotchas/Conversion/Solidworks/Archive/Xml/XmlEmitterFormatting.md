# XML serializer substitutions can change saved-part bytes

The saved-part codec uses compact `<tag/>` framing and adaptive attribute
quotes. A generic ElementTree serializer can insert a space before `/>`, change
quote selection, handle tails differently or rewrite namespaces. Such a change
can invalidate a previously measured output digest even when the XML parses.
Preserve the exact typed emitter dialect and compare every emitted metadata
member against the prior bytes before relying on unchanged native evidence.
Candidate f44f03f19b30c696795a4d2da5b0d956401e498b exposed flagged SAX
imports in a write-only path; replacing the imports must preserve those bytes
and must not suppress the security gate.
