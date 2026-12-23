# Python source may start with a UTF-8 BOM

Parsing Python source after decoding it as plain UTF-8 can fail with `invalid non-printable character U+FEFF`, even though Python accepts the source file. The checked-in `RefillHandoff.py` has such a marker. Decode Python source as `utf-8-sig` before passing text to `ast.parse`, or parse the original bytes with Python's encoding detection. The pipeline register validator uses `utf-8-sig`.
