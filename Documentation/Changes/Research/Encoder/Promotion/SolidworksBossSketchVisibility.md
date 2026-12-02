# SOLIDWORKS Boss sketch visibility in ModelHeader

The research P03 serializer can bind the source archive's `VisibleSketches`
field to an exact pinned request. It checks the source digest and matching
header copies before reading the typed Boolean. The generator writes the value
into both `Header2` and `Contents/Config-0-ModelHeader`. A request may bind the
revision log name independently. Requests that omit both fields retain the
previous output bytes.

The source stores `false` where the frozen source-order candidate stores `true`.
Six fresh-process checks covered the pinned original, history-only, visibility-only,
combined and two explicit Boolean controls. The visibility-only pair changes
exactly one four-byte word in each clear ModelHeader copy, 16 bytes from the end.
Invalid values, conflicting intent and substituted inputs were refused.

The visibility-only candidate SHA-256 is
`7616a0a7298ff1dfaece5713c3a8268055c92efa47c2dfe34ac7e02c5b23c6b8`.
The combined history and visibility candidate SHA-256 is
`1671444ceb5828ca80d1d7d7676ed004b88f5e02fb8c741b0a0fb4154c56749f`.
Both need independent native lifecycle evidence. The public writer admission
rules remain bounded by the current measured profile.

[ModelHeader field evidence](../../../../../re/solidworks/WriterResearch/ModelHeader.md)
