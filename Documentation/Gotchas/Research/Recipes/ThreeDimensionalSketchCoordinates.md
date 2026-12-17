# Three-dimensional sketch coordinate frames

A planar sketch has a model-to-sketch transform and a support plane, while a 3d sketch has no planar support. Treating every sketch as planar would apply an inappropriate inverse transform or require a nonexistent plane. The qualification reader checks `Is3D`, measures 3d points in world coordinates, and preserves the existing inverse transform for planar sketches. Native coordinate behavior still requires controlled capture verification.
