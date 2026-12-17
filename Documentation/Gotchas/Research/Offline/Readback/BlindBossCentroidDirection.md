# A reversal flag needs a frame

The SOLIDWORKS reverse direction flag is relative to the selected sketch plane. A comparison that treats it as a world-axis sign can accept a direction error on an alternate support plane.

For the P03 control, use the normal in the reopened model-to-sketch transform and check the measured solid centroid against the signed half-depth. This check is bounded to the single straight boss with its support plane through the origin. Offsets, drafts, multiple bodies and general extrusion operations require their own measurements.
