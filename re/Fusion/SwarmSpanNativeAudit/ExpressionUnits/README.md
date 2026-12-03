# Exact circular span expression unit observations

The recovered held-out Fusion 2706.1.17 candidate retained the `12.625 mm`
expression. The native API returned `1.2625000000000002` cm before
rebuild, while the open cap remained at `-1.2625` cm. Rebuild moved the
cap to the negative of the live driver. The other edit, `15.375 mm`,
evaluated to `1.5375` cm. Three native saves remained unequal in the
exact strict SDK graph even though all four saved files reopened.

The [source and measurement pins](Inputs.json) bind seven Git blobs at
the recorded revision and 55 native report and transport pairs. The
auditor checks both digests before using a retained observation and
checks all eight recovered stage hashes against the public recovery
record. The historical failed stage remains part of the numeric study
with its failed status. These receipt comparisons do not confer fresh
process or writer qualification.

| Asset group | Literal length rows | Identified held-outs | Binary64 multiply | Binary64 divide | Decimal then binary64 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Circular source manifest, four groups | 19 | 6 | 19 | 19 | 19 |
| Independent draft source capture | 202 | 36 | 202 | 51 | 51 |
| Offset source capture | 237 | 42 | 237 | 72 | 72 |
| Offset expansion capture | 342 | 84 | 342 | 124 | 125 |
| Circular native lifecycle raw batch | 149 | 48 | 149 | 136 | 136 |
| Recovered against-distance native stages | 36 | 36 | 36 | 23 | 23 |
| Held-out reverse native stages | 12 | 12 | 12 | 12 | 12 |
| All | 997 | 264 | 997 | 437 | 438 |

The code compares exact binary64 values from
`float(literal) * 0.1`, `float(literal) / 10`, and decimal division by
ten followed by conversion to binary64. The multiplication and division
predictions differ in 560 rows, including 52 held-out rows. The
observations include repeated expressions and lifecycle states across 77
literal spellings. The measured result does not change the recorded
comparison between the generated archive and the strict SDK reread.
Its five differing cap fields equal `-(live_cm * 10)`, and its driver
field equals `live_cm * 10`. No roundoff differences are discarded.

In the pinned inputs, 938 rows use unsigned literals with one space
before `mm`. Forty rows use a direct minus sign and 19 use the exact
`-( N mm )` wrapper. The 918 non-millimeter display-unit rows are
excluded, including the angle observations from the unequal-axis
capture. There is no separate witness for exponent notation, alternate
whitespace, another parenthesis spelling, or an inch or centimeter
length expression. A targeted search of Fusion capture, observation,
measurement, manifest and receipt JSON file names found the same
parenthesized negative spellings. This defines the observed sample
boundary, not the native parser grammar.

The smallest remaining contrast is to author the same positive,
discriminating distance as a millimeter expression and independently
as a centimeter numeric assignment or explicit centimeter expression.
Capture the exact expression, API value and cap before rebuild, after
rebuild and after reopen. Retain all returned binary64 values. The
current observations establish an arithmetic candidate for the
observed literals. Exact, supported generated-writer admission requires
separate typed, comparator, and native lifecycle evidence.

```text
python -B re/Fusion/SwarmSpanNativeAudit/ExpressionUnits/Audit.py --repository KitCheckout --evidence RetainedNativePacketDirectory
```

The output reproduces [the audit evidence](Evidence.json). The optional
`--freeze` reports current input pins on stdout, without changing any
raw, transport, corpus or committed input bytes. A published study
reproduction uses the existing pins.
