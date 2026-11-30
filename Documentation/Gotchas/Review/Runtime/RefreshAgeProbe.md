# An old cache timestamp did not force refresh

The account automation guide describes age-based refresh for the current open-source client.
In two independent CLI 0.171.0 sessions on 2026-11-30, changing `last_refresh` to
`2000-01-01T00:00:00Z` still allowed successful overlapping calls without rotating tokens.
Successful model execution therefore did not establish refresh independence.

In these disposable test sessions, replacing only each access-token cache with an invalid
probe value exercised built-in unauthorized-response recovery. Both overlapping processes
replaced access tokens, rotated their own refresh tokens, advanced timestamps and exited zero.
Do not modify a live CI credential to perform this probe or call the refresh endpoint directly.
Use dedicated independent sessions and retain only non-secret success receipts.

See [verification evidence](../../../Changes/Review/Runtime/IndependentAccountSlots.md) and the
[official account automation guide](https://learn.chatgpt.com/docs/auth/ci-cd-auth).
