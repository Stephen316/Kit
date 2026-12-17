# Project evidence text can exceed the field budget

Appending verification details can exceed a GitHub Projects text field's accepted size.
During PR #656, a 1,342-character update returned `Column value must be a valid value for text column`.
The existing 999-character value remained unchanged.
A condensed 984-character update succeeded and retained the previous owner's evidence.

Keep the delivery link, revision, owner, bounded result and remaining gates in the project field.
Keep full commands, paths and receipts in the owning register and PR.
Read back the field after retrying a refused update.
These observations do not establish the field's exact maximum size.
