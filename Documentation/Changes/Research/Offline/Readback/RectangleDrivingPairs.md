# Check rectangle dimensions against native point pairs

Run the [offline verifier](../../../../Tasks/ResearchCommandLine.md#compare-retained-solidworks-reopens)
with a retained single-case P01 checkpoint. The checks require a closed
four-edge perimeter, section area, world center, and two enabled driving
distance constraints. Each named dimension must own the correct endpoints.
The expected pairs come from the separate native reopen. The verifier
accounts for the [rotated sketch axes](../../../../Gotchas/Research/Offline/Readback/RectangleLocalDistanceAxes.md)
on the right plane. Only front and right principal frames are covered.

Verifier `9174fc0c48213c6aba9ec97bafde8e29fd01842f` compared local
integration reader `c2bb9e69301c40a7cc6bc0c02f163b53dc60e3f2` with
39 accepted cases from Run28, Run31 and Run34. All 234 archives matched,
including width edits, height edits, inch display and YZ support.

For checkpoint `90fa13f81d2ad8bfd08ec6cb9fb9b9925f2bd0eef0c2945691109ad84167320f`,
a separate SDK control interchanged the parameter identities on the two
distance constraints. All six archives failed only the driving pair check
and the process returned 3. Source archives and native evidence were
unchanged. The partition diagnostic remains visible and the comparison
does not qualify the whole archive or authorize conversion.
