# Pinned measurement JSON needs explicit LF

Expected: a retained measurement file has the same pinned digest in every checkout.

Actual: Windows text output produced CRLF, and the manifest pinned those working bytes. Git normalized the committed JSON to LF, so fresh checkouts differed from the recorded hash although all parsed measurements were identical. Native CAD file hashes were unaffected.

Write measurement JSON with LF bytes, pin those exact bytes and declare `text eol=lf` in the corpus attributes. The saved-edit corpus now does this for its measurements and manifest. Replay still checks the exact file hash, rather than silently normalizing a changed input.
