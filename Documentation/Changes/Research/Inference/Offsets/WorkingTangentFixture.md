# Working tangent fixture requests

`WorkingTangentFixture.Attach(learning, tangent_challenge, run)` checks the
inactive proposal produced by `WorkingTangent.Attach`. It verifies the proposal
digest, frozen baseline, current guard snapshot, normalized control tokens, and
the opposite-setting control linked to each source owner. One request covers
all eligible owners in the working batch. `TangentFixtureRequest.json` reuses
the same generated line–arc–line seed and toggle contrast across working
runs, independent of source model geometry.

The working summary records the proposal and request digests. With no fixture
owner configured, it records a held request. Unattended capture requires
`dispatch=True` at the working entry point, `learning.tangent_owner.automatic`
set to `true`, and the one-slot owner and guard allowances required by the
[owned tangent fixture capture procedure](../../Workers/SolidWorks/Extrusions/Fillets/OwnedTangentFilletCapture.md).
The fixture owner uses the proposal's pinned guard configuration. Capture and
receipt replay remain under the owned dispatcher. The working bridge grants
no rule qualification or publication authority.

Once the owner seals both phases, the bridge runs the
[typed switch and geometry comparison](TangentFixtureComparison.md) and
links its digest in the working summary.

At `962fb8593e444f26279f9dad2be55c616e1a8f5e`, the working tangent planner
replayed a real `Fillet.SLDPRT` receipt and reproduced the three original
controls and the disabled counterexample for owner 36. The original proposal
SHA-256 was `f9f05201597a98069440cf3449f49c2e9b2f8eaa3172ddf6056ad890c07da637`.
Repeated preparation produced fixture request SHA-256
`64b37082d3bac4a8dee4a2be7b3cd4be8d77570c50a2ee82842b603cbcb946a3`.
The process refused altered proposal bytes and counterexamples, absent and
zero allowances, a different guard, and a stopped guard. An isolated positive
allowance reported eligibility with either dispatch opt-in disabled. No
fixture ledger was created and the SOLIDWORKS process inventory remained empty.
The offline process receipt SHA-256 was
`44dbd17ded2c02cb26991ceca3f1273f5ea849ac0023abb2888e93cb0de09286`.
