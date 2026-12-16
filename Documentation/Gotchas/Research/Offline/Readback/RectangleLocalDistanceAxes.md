# A right-plane rectangle uses rotated sketch coordinates

The first rectangle on the front plane had its width on local positive X.
The right-plane variant instead measures width along positive Y and height
along negative X. Sorting endpoints also moves the origin to the second
slot for the negative direction.

Validate the measured frame before interpreting the two native point pairs.
Require one origin endpoint and compare both named distances with their
local operands. Keep the world-coordinate boundary check independent.
Other frames remain outside the [rectangle verifier](../../../../../re/automation/NativeAcceptance/CatalogueReadback/RectangleProof.py).
