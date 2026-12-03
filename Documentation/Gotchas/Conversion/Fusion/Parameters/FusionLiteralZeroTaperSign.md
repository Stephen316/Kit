# Fusion literal zero tapers retain their sign

## Expectation

A model with the literal `0.0 deg` and an evaluated taper of `-0.0` appears to match the supported zero-taper expression under ordinary numeric equality.

## Actual behavior

The pre-fix preparation accepted that model and emitted a positive zero taper. A strict reread returned `0x0.0p+0` in place of the input `-0x0.0p+0`. The two floats compare equal in Python, so ordinary equality did not detect the change.

## Workaround

Compare signed floating-point values in both model admission and strict preparation readback. The supported literal `0.0 deg` requires a positive zero value. Reject a negative zero paired with that literal before candidate generation or destination staging. [SDK and CLI regression](../../../../../tests/Convert/Integration/Fusion/SpanAuthoring/PrepFailTests.py)
