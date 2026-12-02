# Regenerate measured SOLIDWORKS parts from design-only readback

Open the measured SOLIDWORKS part with `open_document(path, strict=True,
include_brep=False)` to read its design history without the B-rep. The returned
document can pass directly to `write_document`. To store it between calls, use
`CadDocument.to_json()` and restore it with `CadDocument.from_json()`.

Supply the measured destination locator and the original offline measurement
envelope. Kit regenerates the archive from the supported design and compares
the complete matching SDK projection, including the source digest, feature
history and metadata. A difference refuses publication before the writer changes
the caller's stream. The regenerated archive must still match the exact native
receipt. [Measured part publication](SolidworksMeasuredPartPublication.md)

Six Windows Python 3.14.6 integration cases exercised the public SDK and direct
adapter. Both the skew and step controls produced their exact measured archives
from both read modes after a neutral JSON round trip. Changes to source hash,
metadata and body topology preserved the destination bytes and cursor. These
checks reused the measured plain part receipts.
