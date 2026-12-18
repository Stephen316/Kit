# A sharp-exit continuation has a skewed cylinder axis

The smooth line–arc–line fixture recognizes the next straight blend with an
X-parallel cylinder. The sharp-exit control keeps the entry arc and turns its
outgoing edge. A cylinder along that edge would have a rotated axis, so the
old axis test could miss a real continuation.

Check the cylinder axis against the generated outgoing edge direction and
measure the signed transverse distance to that edge. The native receipt
retains the cylinder parameters so offline comparison can recalculate the
classification. A missing continuation counts only after fresh reopening
establishes an actual smooth-entry blend. See the [sharp-exit
counterexample](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/Fillets/TangentSharpExitChallenge.md).
