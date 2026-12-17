# Working-file measured boss comparison

Strict working-file intake now sends sources with a decoded cut owner to the
automatic retained boss comparison. The challenge output records the per-source
comparison, and the working receipt and `Results.txt` report a measured boss
depth or a held reason. Other unresolved findings and cut holds remain in place.

The comparison is limited to retained, build-verified P04 sources and exposed,
same-shape P03 controls. It does not publish a rule, establish `D1` semantics or
claim native conversion acceptance. The underlying offline batch comparison was
verified on two retained P04 probe sources; the complete launcher integration
requires its separate end-to-end verification.
