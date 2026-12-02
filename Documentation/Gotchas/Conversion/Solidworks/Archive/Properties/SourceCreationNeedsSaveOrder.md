# Source creation history requires a consistent save time

The constrained P03 source and the early source-order candidate use independently
chosen save contexts. The candidate's July clock precedes the source's November
save. Retaining source creation while leaving that target clock in place breaks
the known save order. Reusing the source's last modifier would also obscure the
new save context.

Project the source creation time from the core member and the independently
correlated ModelHeader. Supply a target modifier and a target time at or after
the previous source save. Apply the same target context to every save-clock
owner before qualifying a complete archive. The research XML generator checks
the order and rejects an earlier target time.

[Source-core verification](../../../../../Changes/Research/Encoder/Promotion/SolidworksSourceCoreHistory.md)
