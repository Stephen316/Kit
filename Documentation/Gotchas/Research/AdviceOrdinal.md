# A replay can borrow another decision's charge

At 423c08d8 the projection command checked the configured authorization digest
and provider dispatch but copied the charge number directly from Request.json.
A process replay returned a second decision as charge one, three, zero, true or
four under a three-call limit. Removing the authorization journal also went unnoticed.

[Bind the reservation](../../Changes/Research/AdviceCharge.md) before dispatch.
Compare the original record on restart, including JSON types. Counting all requests
again cannot identify the original ordinal after later spending.
