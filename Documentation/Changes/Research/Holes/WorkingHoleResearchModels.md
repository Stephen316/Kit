# Working hole research models

`WorkingHoleModel.Attach(learning, depth_challenge, termination_challenge, depth_result, termination_result, run, save, hash_file, working_reader, targets)` requires a qualified termination receipt and its frozen source roster, and replays a matching qualified depth receipt when available. It invokes `RunHoleResearchModel.py` in the pinned capture checkout, then checks each returned source, owner, build, model field and proof pin before emitting `HoleResearchModel-<source-sha256>.json` in the working run. Held sources receive separate held artifacts; an existing successful model is not silently replaced or presented as current when replay fails. The model remains research-only: support, native writeback and acceptance are not established.

Offline verification exercised missing-qualification holds, per-source artifact custody and rejection of an invalid isolated subprocess payload. No qualified positive model or native capture was available for this change.

The working runner now links the model to each matching strict receipt and prints the outcome. A scratch replay with the real hole-simple source and strict document preserved a missing-challenge hold and refused a changed artifact.
