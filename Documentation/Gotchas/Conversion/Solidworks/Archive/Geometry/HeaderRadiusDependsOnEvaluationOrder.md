# Header radius depends on binary64 evaluation order

Computing the half-diagonal with a general distance routine gives the
same geometry within tolerance. It can round one binary64 step away
from the value saved in the measured SOLIDWORKS ModelHeader. The
23 mm height contrast and other P01/P03 controls expose the difference.

For exact standalone header reconstruction, compute the three offsets
from the midpoint to the upper bound. Add the squared X and Y offsets,
then the squared Z offset, and take the square root. Keep existing
tolerance-based reader and historical constructor profiles explicit.

[Whole-header comparison](../../../../../Changes/Research/Encoder/Promotion/SolidworksModeledPartHeader.md)
