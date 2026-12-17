# Extrusion dimension learning

Run RunSolidWorks with the learning profile and a part containing an ambiguous
extrusion. Challenges.json records the inferred length bindings under extrusions,
alongside disjoint retained challenges. Inspect extrusion_candidates in the
working receipt for the owner, source offsets and candidate values in metres.
The learner requires changing native measurements, unique matching dimensions
inside the owner and agreement on other retained cases. It keeps shared fields
on unseen dimension sets provisional and never publishes these candidates.

At 5d6a69ce491425b4754fb1d43ff9c8e88883d381 run 20261217-204219-986514
used 45 training saves and 45 separate retained challenges. Midplane matched
8 saves, offset-start, thin and two-direction each matched 10, and 7 up-to
controls matched none of those shapes. No counterexample appeared in this
sample. Three blind-ending families agreed on D1 across 60 observations.
The original part yielded a 0.01 m candidate at offset 24295 on feature 38.
Its D1-only shape remains held. All cases were previously exposed and cannot
qualify these bindings for native publication.
