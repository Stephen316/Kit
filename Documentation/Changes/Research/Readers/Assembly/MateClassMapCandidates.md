# Mate class map candidates

`AssemblyMateCorrelation.Inventory` now includes `class_reference_candidate` where the first typed class declaration and a later class reference resolve to the same entry in the existing archive map reader. It refuses duplicate first-class declarations and leaves unknown tokens unresolved. The candidate explicitly records the unverified premise that the mate stream's initial integer is its inherited class-map base; it does not change `class_status` or authorize a native kind correlation.

Offline inspection of the retained three-mate camshaft assembly produced a provisional `moMateConcentric` candidate for its second mate at class index 193. Changed base and duplicate-declaration challenges held. The same candidate pattern appears in six retained assemblies, but a pattern is not loader proof. A source-bound loader observation of the stream map base is still required before promoting any reference. No vendor application was started.
