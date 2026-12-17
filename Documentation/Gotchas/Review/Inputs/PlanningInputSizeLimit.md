# Planning input growth can block generated review

## Expectation

A complete planning input and its generated views can be reviewed and reconstructed within the overall review context budget.

## Observed behavior

The consolidated planning links file exceeded the review reader's 160,000-byte per-file limit. The reader marked it omitted, so generated reconstruction correctly refused to establish complete coverage even though the fixture and generated files were valid.

## Workaround

The reader allows up to 200,000 bytes only for `Documentation/Planning/Links.json`. Keep its complete before and after contents in the existing overall context budget and reject larger, missing or omitted inputs. Do not mark the generated views covered without exact trusted reconstruction.
