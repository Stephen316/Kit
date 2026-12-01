# Git text patches can contain legacy bytes

Git can classify NUL-free Windows-1252 source as text and emit the original bytes in its diff. A fatal UTF-8 decode then aborts preparation even when other changed source is reviewable. [Review evidence](https://github.com/TryUniCAD/Kit/pull/432#discussion_r4747436591).

Check patch and full-input byte encodings before decoding. Exclude undecodable source, retain its material path inventory and prevent approval while finishing the remaining scoped assessment. Do not silently substitute replacement characters or claim the legacy source was assessed. The real Git collector process cases cover legacy bytes mixed with valid text and valid multibyte UTF-8; execution remains pending in the native queue suite.

The byte check uses the pinned runtime’s [UTF-8 validator](https://nodejs.org/download/release/v22.18.0/docs/api/buffer.html#bufferisutf8input).

A complete UTF-8 patch can also omit unchanged legacy bytes outside its context. Source blob classification must therefore be checked independently of whether that patch was selected in full. The forced-text legacy-tail process case exercises this path without replacing source bytes or trusting the model verdict.

Renames also preserve evidence obligations: inspect both original and destination paths when classifying excluded material. A neutral destination name is not evidence that the original acceptance record became ordinary documentation. The renamed-record Git process fixture covers this boundary.
