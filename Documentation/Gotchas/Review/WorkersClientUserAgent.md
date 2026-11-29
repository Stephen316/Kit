# workers.dev client user agents

The deployed health and signed-ping requests initially returned Cloudflare error 1010 with Python urllib's default user agent.
The request did not reach the Worker.
Cloudflare documents this Browser Integrity Check behavior on its managed workers.dev zone.

Use a descriptive application user agent such as `KitReviewerSetup/1.0` for operational probes.
The same deployed endpoint then returned health 200, unsigned-request 401 and signed-ping 200.
Security headers remained present and no Cloudflare protection was disabled.
The GitHub Hookshot user-agent health probe also returned 200.

See [Cloudflare error 1010](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-1xxx-errors/error-1010/).
