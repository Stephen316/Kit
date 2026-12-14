# Windows planning generation requires UTF-8 mode

The planning builder writes UTF-8 but reads maintained pages through the Python process default encoding.
On this Windows host, the locale encoding caused an immediate freshness check to disagree with a just-generated output containing non-ASCII text.

Run both generation and verification with `PYTHONUTF8=1`.
Use the same pinned runtime and `PYTHONHASHSEED=0` for both commands.
After setting UTF-8 mode, the unchanged builder generated matching views.
This setting affects developer planning verification only; it does not change any CAD acceptance boundary.
