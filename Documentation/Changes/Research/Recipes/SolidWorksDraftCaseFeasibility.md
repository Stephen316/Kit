# SOLIDWORKS draft case feasibility audit

The offline [draft case audit](../../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) proves finite-domain conflicts before a proposed held-out corpus is created. Run `python3 re/solidworks/RecipeDrafts20261217/Cases/CheckFeasibility.py` to print its audit as JSON. Input file hashes and a caller-supplied source revision label are recorded. No native authoring or CAD validation is performed.

The default audit visited all 325 scopes, examined explicit integer controls in 42 scopes, and proved five scopes blocked. It is intentionally incomplete: it cannot establish feasibility of the remaining scopes, and it does not generate variations, held-outs, invalid cases, or an independence seal. Two runs produced identical JSON SHA-256 `27707730093e3e5ada7437c17e6fbcd0be2e408bb05a35cc48f3f51c46992a67`. The case generator and requested independence checker remain unimplemented pending resolution of the contradictory domains and requirements.
