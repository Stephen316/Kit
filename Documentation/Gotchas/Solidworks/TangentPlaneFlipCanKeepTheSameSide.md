# Tangent plane flip can keep the same cylinder side

For the g2 cylinder tangent recipe, flag 32 produced a plane at X = -10 mm.
Batch `903cb86f82ae7b40` still reports X = -10 mm after insertion with flag 288
(Tangent plus OptionFlip).

Store the model-space face pick at the intended positive-X contact point and
check the resulting plane location. Native capture must confirm whether the
explicit pick selects the positive branch on the registered build.
