# Registry progress during ticket publication

Run registry qualification as usual. While capturing, the owner publishes the
summary and releases the learning result lock before it builds repair tickets.
Terminal publication still writes the ticket index before the summary.
The owner skips native discovery when there are no failed results. Otherwise
it indexes recipe names by path, file identity, size and modification time
within the run. It reads selected case files again before using their evidence.

A replay of four retained boundary and sweep tickets against the read-only
ledger produced six identical JSON files on cold and warm passes compared
with the prior implementation. The capturing summary reported four holds.
This comparison does not measure live throughput or native acceptance.
