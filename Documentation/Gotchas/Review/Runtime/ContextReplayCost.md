# Context replay cost

A source-byte page limit does not bound the cumulative cost of an interactive
review. Run [46639152730](https://github.com/TryUniCAD/Kit/actions/runs/46639152730)
read all 59 required sources in 67 reads, made 126 tool calls and accumulated
19197134 input tokens before returning a verdict. Most tokens were cached context
replayed through successive model requests. It reached its allowance even though
source delivery was complete.

Fit one immutable assessment packet before execution, reserve output and client
overhead, and remove lower-ranked excerpts until it fits. Disable browsing,
continuation and automatic transport retries for that mode. Low reasoning effort
and the default service tier reduce unnecessary work. Preserve semantic approval
and mandatory evidence checks separately from execution completion.

The pinned [model catalog](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/models-manager/models.json)
supports low effort and a maximum 872000-token context. The pinned
[configuration schema](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/core/config.schema.json)
defines the request and stream retry controls. Native spend observations remain
a safety check; they can arrive after tokens were consumed. Hosted cost and
quality for the fitted path remain unmeasured until trusted deployment.

The pinned client ignores retry overrides under its built-in `openai` key.
Use the internal scoped provider entry with the same `OpenAI` identity, managed
OpenAI authentication, default backend routing and Responses protocol to apply
zero retry settings. No credentials or requests are redirected to another
service. [Pinned provider merge and routing](https://github.com/openai/codex/blob/ccf9be8cc458bd6b8336fe84d68d8893f2691a5e/codex-rs/model-provider-info/src/lib.rs).
