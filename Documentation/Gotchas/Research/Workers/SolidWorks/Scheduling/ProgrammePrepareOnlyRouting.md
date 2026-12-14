# Programme prepare-only routing

Expected: forwarding `--prepare-only` through modern `kit run solidworks` would produce the catalogue plan without execution.

Actual: `CatalogueProgramme.py` owns durable programme controls and explicitly refuses forwarded `--prepare-only`. The proposed qualification planning command was caught by source inspection before execution. No native application or controller job was started by that proposal.

Workaround: use the trusted checkout's absolute `re/automation/InferenceGrid/RunFeatureCatalogue.py` with `--batch-format solidworks --prepare-only` and the same exact committed catalogue/case input. Its source root comes from the script path. Assert the sample roster and absence of a controller store, then use an unused separate directory for the actual public programme invocation. Do not remove the programme guard or reuse the planning directory as an executed programme.

[Qualification composition](../../../../../Changes/Research/Catalogue/FilletQualificationComposition.md) retains the scope and acceptance limits.
