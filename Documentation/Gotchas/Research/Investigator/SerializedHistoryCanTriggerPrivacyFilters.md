# Serialized history can trigger privacy filters

Expected: a previously checked source result remains safe in a shortened history projection.

Observed: serializing the result into a JSON string doubled source backslashes.
The public-text checker interpreted some escaped source fragments as private network paths and rejected the real retained history index.

Build bounded structured projections from checked values.
Do not serialize structured source results into new excerpt strings.
Run the public check again on the final index and each page.
Keep the original result digest and explicit truncation flag.
The read-only campaign replay passed after this correction, with all original charge and state bytes preserved.
