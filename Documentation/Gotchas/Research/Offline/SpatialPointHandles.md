# Spatial point headers resemble endpoint handles

In the counted spatial sketch point array the word at byte 64 can be
the value 14 followed by three binary64 coordinates. Reading a second
handle at 66 consumes coordinate bytes and may yield a plausible index.
Use the array count, contiguous spans, layout and pinned raw record check.
Keep planar geometry and unsupported variants separate.
