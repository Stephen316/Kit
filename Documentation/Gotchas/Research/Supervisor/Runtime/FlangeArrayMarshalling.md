# Array element types affect flange insertion

Batch `bbc783d9dd79cfc9` reached the edge association call after sketch
creation. The native error was `swEdgeFlangeError_EdgeNotSpecified` despite
a single edge in the builder. The old phase label grouped this with the
subsequent property assignments. Those assignments had not executed.

The installed interop exposes both parameters as objects marshaled as
VARIANTs. The installed C# example preserves typed arrays. Constructing a new
object array changes the element type from IDispatch to VARIANT, as measured
with `Marshal.GetNativeVariantForObject`. Pass typed arrays directly. Whether
the failure also involves stale geometry references requires a new capture.
