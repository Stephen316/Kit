# Centerpoint slot width research capture

The SOLIDWORKS research catalogue adds `centerpoint-straight-slot-width`, a separate XY sketch recipe with 30 mm cap-center separation and a driving `width_mm` dimension. The builder fixes the construction spine and dimensions a cap diameter. Width accepts 2–20 mm, defaults to 10 mm, and edits the default to 6 mm. Existing `centerpoint-straight-slot` inputs retain their fixed geometry and original recipe identity.

The existing native measurement and checker paths compare the reopened cap centers and radii, boundary lines, perimeter and region area against each case. Capture and edit controls through the regular catalogue workflow with an isolated output directory and pinned checkout. These are research cases and do not establish native conversion acceptance or a reader decoding rule.

Offline verification compiled cases at 2, 10, 19, and 20 mm, checked that each receives a distinct in-domain edit, and rejected 1 and 21 mm. Retained fixed centerpoint slot, fixed circle and parabola cases compiled unchanged. The full authoring source set, including the staged C# files, compiled against the installed interop assemblies; the C# configuration validator accepted all four compiled cases. No SOLIDWORKS process was started. Native authoring, constraint solving, reopen measurements, and checker results remain unverified.
