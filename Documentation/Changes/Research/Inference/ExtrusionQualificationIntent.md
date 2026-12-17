# Extrusion qualification intent

`FreezeExtrusion.Freeze(path, batch, recipe, exclusion_tokens, source_pins)` writes a new intent for a retained extrusion candidate and two compiled cases. It records the candidate digest, build and revision pins, source pins, and the supplied exclusion tokens. It recomputes control tokens and rejects overlap with the exclusions or the other case. The destination must be new.

The caller must supply the complete frozen exposure registry, including all training and retained challenge evidence, bind its source pin to the actual registry, and enforce exclusive ownership and freeze-before-capture ordering. This file alone cannot prove those conditions, authorize native capture, or qualify or publish a rule. Later validation must verify the intent and capture evidence independently.

A fresh Python process wrote an intent from the 2026-12-17 challenge batch with a synthetic exclusion token in a temporary directory. This smoke check did not establish independent native evidence or exercise an exposure registry.
