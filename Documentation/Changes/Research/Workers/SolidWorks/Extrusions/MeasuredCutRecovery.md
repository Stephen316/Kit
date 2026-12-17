# Measured cut recovery

Run the working-file launcher with a pinned learning profile. For conditional cuts,
inspect the P04 experiment in Challenges.json. Its held_transitions records link
each parked case to its original job, input hash and semantic overlap proof.
Discovery cases do not count as validation.

Set learning.cut_owner to the pinned owner config path, its sha256, an absolute
persistent directory and a fixed capture_budget of zero to two calls. Zero freezes
a pair for inspection. Keep that directory across restarts. A positive allowance
still requires supervisor admission. Do not replace an exhausted policy.

At e34752e4e5db9b43e79e4c39bb145b849a944ab7 the two retained P04 working files
matched blind depth 0.004 m and absent through-all depth. Run37 supplied two
disjoint discovery cases. The separate frozen validation pair had digest
81d487ac562d327de69777539928f1823e3b2ce2a5af7346e7c9dcd7c3fea4a8.
The launcher reported two holds and zero attempts. Fresh qualification and
native conversion remain open.
