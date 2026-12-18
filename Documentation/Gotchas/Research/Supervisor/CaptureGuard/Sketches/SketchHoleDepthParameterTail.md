# Sketch-hole length parameter value and flag

An ordinary `moLengthParameter_c` ends with an `f64` value followed by the `f68` byte. The byte is zero in the measured blind sketch-hole controls. A nonzero flag can add a second `f64` that the loader copies into the live parameter. Reading an unconditional double at the record tail can give the wrong depth, especially when another candidate value equals a display copy.

Follow the owned display-handle-dimension chain from `moEndSpec_c.f18`. Check the typed flag before resolving the last nine bytes and read the first eight as the declared metre value. Keep alternate flag branches held until their source and runtime semantics are qualified.

[Loader evidence and offline replay](../../../../../Changes/Research/Workers/SolidWorks/Operations/SketchHoleOwnedDepth.md).
