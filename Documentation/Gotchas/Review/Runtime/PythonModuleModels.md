# CodeQL module names require member access

Audit [46208802809](https://github.com/TryUniCAD/Kit/actions/runs/46208802809/job/141180222611) retained Python findings after concrete path and command validation was added.
The new model rows used dotted type roots such as `Security.ResolveInput`.
CodeQL interprets dotted type names as class-instance references rather than nested module imports.

Use the top-level module root and explicit member steps, for example `Security` with `Member[ResolveInput].Member[ResolveInput].ReturnValue`.
Model only a boundary that has already resolved symlinks and checked canonical containment.
An intermediate lexical result can still resolve outside its apparent root and must not be treated as fully sanitized.
The reviewer now models `ResolveSafe`, which canonicalizes the original path and checks its permitted roots before returning.
An isolated process control with that containment check removed fails all five escaping-path cases.
Passing process probes does not establish that CodeQL resolved the intended model; rerun its real analysis.

See [module imports](https://codeql.github.com/docs/codeql-language-guides/using-api-graphs-in-python/#module-imports) and [custom model types](https://codeql.github.com/docs/codeql-language-guides/customizing-library-models-for-python/#types).

See [path containment recommendations](https://codeql.github.com/codeql-query-help/python/py-path-injection/) for canonical normalization before safe-root validation.
