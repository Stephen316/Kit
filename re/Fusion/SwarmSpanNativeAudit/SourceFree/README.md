# Verify a source-free Fusion circular span

The three requests use only title, circle center and radius, and independent
distance values in millimeters. The constructor and SDK revisions are fixed
in `Requests.json`. The two held-out requests were selected independently
and withheld until after the producer revision froze. The verification code
and numerical formulas are committed before execution.

```text
python re/Fusion/SwarmSpanNativeAudit/SourceFree/Verify.py --producer FrozenProducer --sdk FrozenSdk --output UnusedDirectory
```

The generator runs in a fresh directory containing just the request JSON.
The process guard rejects native archive input opens, CAD automation imports,
child process dispatch and network connections. The SDK and ordinary CLI
must read the exact generated archive and return the same complete neutral
graph. An independent cylinder calculation checks bounds, area, volume and
center. The paired archive checks cover saved solid, profile and sketch roots,
their typed references, and the four reciprocal distance and taper bindings.
The constructor also emits an unbound `length` user parameter. The verifier
checks this separately from the four feature-owned drivers.
Strict conversion from persisted neutral JSON must refuse and leave an
occupied native destination unchanged.

The report pins exact candidates and request bytes from the run. Fresh
document identifiers allow later runs to emit different archive bytes for
the same shape. The expected geometry and semantic relationships must
remain the same. Keep exact candidate bytes from this run for native
measurement. This offline evidence does not qualify public native writing
or establish load, rebuild, edit, restore or reopen behavior in Fusion.
