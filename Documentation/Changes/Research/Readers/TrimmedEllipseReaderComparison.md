# Compare trimmed ellipse sketches

The research registry compares a measured native partial ellipse with a typed reader `arc_ellipse` using its center, axes, radii, endpoints, angular sweep and numerically integrated arc length. It refuses ambiguous equal-length complementary arcs, nonplanar observations and a full ellipse in place of a partial ellipse. The existing no-extra-curves check remains in force. This comparison does not change the reader or establish conversion acceptance.

Offline verification used reader revision `2db4199026dc3fbc68c81fa218b1bed62eab7e1e` and the three retained partial-ellipse baseline and units files in `Registry/g2`. Each measured entity matched the decoded arc; altered trims, length, endpoints, axes and duplicate decoded entities were rejected. These files share one fixed geometry, so they do not prove generalization to held-out geometry. The 3D sketch still lacks typed reader lines. No native application was started.

The integrated registry structure replay returned read for partial-ellipse. Its retained saves share one geometry.
