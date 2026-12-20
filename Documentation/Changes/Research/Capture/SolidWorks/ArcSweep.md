# Compare the measured circular arc sweep

The structural registry replay checks a circular arc's midpoint and length
alongside its center, radius, endpoints and construction flag. Keep the
reopened midpoint and length in millimetres. Missing measurements hold the
arc. The pinned reader orders endpoints counterclockwise, so a negative
angular difference wraps through the angle boundary.

The offline replay checked 135 measured arcs across 92 distinct archives
from nine recipes. The pinned reader matched every observed arc. A separate
comparison reconstructed each measured sweep and its complement. All 135
measured sweeps passed and all 135 complements failed. This checks retained
sketch geometry only. No new native capture or conversion was performed.
