# Invalid-key probes depend on public transport

An invalid public API key was expected to produce an authentication error
in the reviewer container check. The pinned client instead reported public
WebSocket connection errors, so no HTTP authentication verdict was measured.
A TLS probe to another service did not qualify that API path.

Use the controlled local HTTP 401 fixture with the actual client. Assert
that the fixture completed its response and the client reported that exact
rejection; retain reader startup, no source reads, no review output, native
TLS and mount checks. Do not accept a connection error as authentication
coverage or use real account credentials in the fixture.

[Failed queue shard](https://github.com/TryUniCAD/Kit/actions/runs/46423733706/job/141866009256)

The environment-selected container branch also triggered CodeQL's
`js/user-controlled-bypass` query on queue candidate
`a564970cee8684f3d4a8e81c406fa482aa33ca10`. Select the container suite through
its dedicated `RunContainer.cjs` entry point rather than an environment
condition around authentication checks. Keep the real client rejection and
independent TLS and mount assertions in that entry point.
