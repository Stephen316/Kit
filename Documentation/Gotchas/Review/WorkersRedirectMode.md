# Workers fetch rejects the error redirect mode

The first actual app-token probe signed its JWT successfully, then failed before receiving any GitHub HTTP response.
Cloudflare Workers accepts `follow` and `manual` redirect handling, while `error` is unsupported.

Use `manual` for authenticated GitHub calls and reject every unexpected response status.
The Worker never follows a redirect with app credentials.
After that repair, a real workerd process obtained an installation token and ignored the deliberately inadmissible delivery without dispatching, reacting or reviewing.
No account authentication or model execution was involved.

See [Cloudflare Request redirect behavior](https://developers.cloudflare.com/workers/runtime-apis/request/).
