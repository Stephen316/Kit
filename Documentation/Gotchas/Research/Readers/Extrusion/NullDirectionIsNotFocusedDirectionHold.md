# Null extrusion direction is not a focused direction hold

A strict read may report a provisional authored reverse flag and still leave
the neutral extrusion direction null. The rectangle reader silently returns the
old model when its cached trim surface is absent; the generic typed-prism path
can also return the old model when the line loop is unsupported. Neither path
records that missing vector as a focused hold. Gap ranking reports the same
generic direction/frame/operation uncertainty for populated and null vectors.

Do not treat a provisional reverse flag as a world vector or a generic gap as a
specific missing-direction count. Check the actual neutral direction, and use
only a source-bound, typed owner and frame to investigate it. See the bounded
[direction investigation](../../../../Changes/Research/Working/ExtrusionDirectionGap.md).
