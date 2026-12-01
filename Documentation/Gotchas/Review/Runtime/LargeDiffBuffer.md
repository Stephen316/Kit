# Git patches can exceed the excerpt allowance before selection

The immutable collector originally buffered each complete Git patch before selecting its small excerpt. A text addition larger than 128 MiB, or a replacement with enough removed and added content, can overflow that buffer even though the selected packet is small. [Review evidence](https://github.com/TryUniCAD/Kit/pull/432#discussion_r4747686927).

Handle the subprocess output-limit error as an unavailable diff, retain its path in excluded material and prevent approval while finishing the remaining assessment. Do not mask other Git failures or claim the source was assessed. A real Git process case covers a text addition larger than the buffer; execution remains pending in the native queue suite.

The full-source collector's 160,000-byte generated-view threshold cannot establish coverage for an adaptive excerpt. Adaptive review requires exact reconstruction at every generated-view size; otherwise it returns a nonapproving assessment.
