# Focused reader scope holds

The working cut, midplane and relationship readers now name unmet stream,
owner and collection requirements instead of exposing unpacking or stream
lookup errors. The same strict scope checks still apply; these holds do not
establish additional feature semantics or native acceptance.

An offline comparison used the four ranked fault groups and the P04 and
catalogue end-mode controls with the compatible reader. It covered 59 source
files: the 39 multi-operation cut holds, one missing-stream hold, three
midplane holds and four relationship holds now name their unmet conditions.
All 11 successful P04 cut reads, four successful end-mode relationship reads
and four successful end-mode midplane reads remained identical. The V8 files
were used only to observe failures. No vendor application was run.
