FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb
COPY Runtime/WriteTrust.cjs /opt/kit-review/WriteTrust.cjs
COPY Bundle/Reader.cjs /opt/kit-review/Reader.cjs
COPY Bundle/References.cjs /opt/kit-review/References.cjs
COPY Bundle/BundlePath.cjs /opt/kit-review/BundlePath.cjs
WORKDIR /etc/ssl/certs
RUN node /opt/kit-review/WriteTrust.cjs
WORKDIR /
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt CODEX_CA_CERTIFICATE=/etc/ssl/certs/ca-certificates.crt
RUN npm install --global --ignore-scripts @openai/codex@0.171.0
COPY Runtime/InstallCatalog.cjs /opt/kit-review/InstallCatalog.cjs
RUN node /opt/kit-review/InstallCatalog.cjs
USER node
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 CMD ["codex", "--version"]
