# A public repository can publish a private container

The default-branch image workflow succeeded, but GitHub initially marked its new container package private.
Anonymous runners therefore could not pull it and used the trusted build fallback.
The package visibility dialog also disabled Public because organization package publishing policy did not allow it.

The owner explicitly authorized enabling public publishing in organization package settings and changing the reviewer image to public.
Other package visibilities were not changed.
Verify the package's actual visibility and anonymous access to its immutable manifest after the change.

Image publicity does not publish runtime credentials.
This image copies only a public certificate-export script and installs the pinned public client.
Account authentication is mounted only during the protected hosted job and never becomes an image layer.
Keep app signing and webhook secrets in their encrypted service stores.
