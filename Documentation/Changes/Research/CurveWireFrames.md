# Projected wire geometry in training traces

For multiple edges see [connected wire paths](ProjectionWirePaths.md).

Run [ParentContrasts](ParentContrasts.md) with the pinned reader and a training manifest.
Inspect `typed_traces` for `curve_geometry_probe` after the local face array.
The probe bounds two compressed frames, compares their expanded bytes and
uses the existing Parasolid scanner to check opposite fins, one line carrier and
reciprocal endpoints. It retains unread spans and unresolved vertex rows.
The probe source participates in reservation pins. Recreate reservations before
using changed code.

For a baseline XY block, positive direction and a single selected line on a
Front Plane offset with Reverse disabled, `configured_projection` compares
unordered endpoints in millimetres against both cap heights. This assumes
model coordinates. It does not measure a transform, prove the face owner,
identify a source among coincident sketches or change qualification.
See [duplicate payloads](../../Gotchas/Research/DuplicateWirePayload.md).

At `8361a33` with reader `2db4199026dc3`, two offline runs on nine exposed
programs with two saves each produced identical reports per manifest.
All 18 matched the requested upper cap within 4e-15 mm and missed the
opposite cap by 10 mm. Reversing endpoint order preserved the result.
A 1 mm shift or swapping the expected cap removed the match.
The offline replay refused 269 frame mutations and 126 unsupported input
configurations. Prior case results outside the new probe and projection review
were unchanged. No native opposite-cap case or independent validation was run.
