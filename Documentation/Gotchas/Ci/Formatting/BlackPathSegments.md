# Black exclusion expressions must match full path segments

The former exclusion expression `(examples|modules|re)/` also matched the end of `ReviewCloudflare/`.
Black therefore skipped project-owned Worker source and deployment process cases even when those paths were passed explicitly.

The expression now requires the beginning of a path or a slash before the excluded directory name.
Existing research, vendor and example exclusions retain their scope.
Worker formatting is verified with the same formatter without excluding its directory.

The same expression also excluded directories ending in `Core` and `Wire`.
The first full CI run with the corrected boundary identified 31 existing files needing formatting.
Those files were formatted with the pinned Black release, and every before/after Python syntax tree was identical.
This repair changes formatting only and establishes no CAD acceptance.
