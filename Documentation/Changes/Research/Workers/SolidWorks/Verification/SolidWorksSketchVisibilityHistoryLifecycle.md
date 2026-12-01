# Measure the SOLIDWORKS visibility and history candidate lifecycle

The combined P03 candidate passed fifteen serial native stages on
SOLIDWORKS 34.4.1.1011. A distinct process edited each width, height
and depth driver. The edited volumes were 8200, 9200 and 9600 mm³.
All three restored to 8000 mm³. The six saved states reopened in
fresh processes, and all owned processes exited normally.

The independently authored source stores sketch visibility false.
A separate contrast archive stores true. Both returned true from
the two documented native preference accessors and hidden from
the per-feature accessor. The combined candidate and its saved
reopens matched that native presentation. The first attempt's
direct Boolean comparison refused before opening the candidate.

The strict SDK reread the six saved models and projected the
correct drivers. The native partition geometry has the measured
body. Its B-rep still needs a portable body owner. Each strict
saved header read refused the two-user table. A separate anchored
trailer measurement found the expected word in both header copies,
with the complete saved header and history still unqualified.

[Exact controls, measurements, archives, and SDK results](../../../../../../re/solidworks/measurements/2026/P03VisibilityHistoryLifecycle.json)
