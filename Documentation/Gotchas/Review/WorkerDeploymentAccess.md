# Worker deployment and onboarding access

## Expected behavior

An active account-scoped token with Workers Scripts edit can publish a free Worker.
Workers Scripts read alone permits inventory reads, but does not authorize upload.

## Observed behavior

The initial account had no workers.dev subdomain.
Cloudflare returned error 10007 and instructed the owner to open Workers and Pages.
The owner opened that page and the existing account acquired its free subdomain.
The deployment bundle built successfully, but script upload returned no access to the specified resource.
Account reads, script inventory and token verification still succeeded.
Those reads do not prove deployment permission.

## Procedure

Initialize Workers and Pages without upgrading the subscription.
Give the account-scoped token Workers Scripts edit for that same account.
Use the private token channel; do not place the token in a command, log or repository file.
Retry a disabled webhook deployment and verify the endpoint before enabling dispatch.
No paid runtime or account-authenticated model execution belongs in this Worker.

The owner changed the existing token to Workers Scripts edit.
The same CLI deployment then succeeded on the existing free account without a plan upgrade.
An existing account is sufficient; a dedicated account is not required.
