# Blind depth control learning

`BlindDepthLearning.Learn` examines P03 native control rows in two cohorts. It
requires at least two non-overlapping cases in each, exposed training evidence,
and validation evidence disjoint from all exposure tokens. Every case must
contain a native depth edit. Candidates are bounded by the exact decoded family,
schema, operation, termination and scalar name; each candidate must have edited
depth evidence in every case. `Project` requires that exact shape. Results are
candidates only and do not publish a rule or establish working-file acceptance.

Offline verification observed four retained P03 cases and correctly held their
already exposed evidence from validation. A separate simulation using four real
cases and a fictional exposure partition exercised the qualification path and
rejected transfer from `depth_mm` to `D1`. The simulation is not an unexposed
validation result. Native capture was not performed.
