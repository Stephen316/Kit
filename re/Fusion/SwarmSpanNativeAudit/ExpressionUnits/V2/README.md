# Independently check the literal V2 candidates

The [frozen plan](Plan.json) records two model-only holdouts and a
conversion collision. Each of the four positive driver literals in the
holdouts has a different binary64 result under multiplication and
division. None uses the earlier `12.625 mm` example.

[The verification result](Evidence.json) binds the producer, SDK and
exact request and archive hashes. Both holdouts preserve the literal
expression, reciprocal centimetre values and projected millimeter
values. Both cap stations match bit for bit in the journal and saved
solid planes, ellipses and points. Strict SDK and ordinary CLI neutral
documents agree. Export from persisted neutral JSON refuses before
changing the occupied native destination.

The collision uses two distinct parsed millimeter doubles whose
centimetre values are identical after multiplication. Generation refuses
the request without creating an archive. Guarded generation reads no
native source archive. The result does not establish a native load,
rebuild, edit or reopen of these exact generated files.

```text
python -B re/Fusion/SwarmSpanNativeAudit/ExpressionUnits/V2/Verify.py --producer LiteralV2.py --sdk KitCheckout --output UnusedDirectory
```
