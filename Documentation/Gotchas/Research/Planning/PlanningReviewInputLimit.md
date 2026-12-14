# Planning inputs can exceed the complete-source review limit

## Expectation

A small task or history addition should retain complete planning-input review and generated reconstruction.

## Actual behavior

The review source reader previously refused a changed blob above 160,000 bytes.
The offline replay's verbose task records grew `Links.json` to 160,135 bytes.
The planning-review process then reported incomplete input and failed its budget integration check.
Duplicated integration history also made the delivery snapshot unnecessarily large.

## Workaround

Keep task fields concise and retain their full explanation in the linked owning document.
Store complete historical observation pairs in a dedicated evidence file with explicit snapshot links.
Preserve every current record and its ownership, dependency, scope and acceptance evidence.
Regenerate the planning views and rerun the real planning-review process.
The reader now permits up to 200,000 bytes for the planning links file only. Keep the complete input within the overall context budget, retain all assertions and never claim that omitted input was reviewed. See the [capacity change](../../../Changes/Review/Inputs/PlanningInputReviewCapacity.md).

See [the source reader](../../../../.github/scripts/Review/Input/ReadSource.py), [preserved history](../../../../re/OfflinePartCorpusReplay/DeliveryHistory.json) and [task records](../../../Planning/Links.json).
