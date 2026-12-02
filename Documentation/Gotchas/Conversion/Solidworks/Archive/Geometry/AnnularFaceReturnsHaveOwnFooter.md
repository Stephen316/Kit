# Annular face returns have their own footer

The ordinary P03 face-return reader expects a final null. D19's annular
chooser reaches its nulls inside the counted `f10` reference rows. Its
shared enclosing return begins after the row references and has five
words.

Read the declared face and null references before the annular footer.
Do not advance using the rectangle reader's terminal null convention
or treat the reference bytes as padding.

[Annular chooser evidence](../../../../../Changes/Research/Encoder/Promotion/SolidworksAnnularChooserAliases.md)
