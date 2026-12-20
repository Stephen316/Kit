# Parabola length can disagree despite matching defining points

In batch `33977720fe4613ea`, the 3 mm focus control matched the requested
apex, focus and endpoints in all seven observations. The segment API
reported 27.139281425397858 mm. Integrating the specified parabola gave
27.13928029261016 mm. The difference exceeds the 0.000001 mm absolute
limit and the relative tolerance. The sketch matcher therefore reported
no matching entity despite the correct point positions.

Keep the raw result and rejection. Compare the sampled native speeds with
the segment length and analytic prediction on a qualified fresh run.
Defining points alone cannot distinguish an interior shape difference
from a length measurement discrepancy.
