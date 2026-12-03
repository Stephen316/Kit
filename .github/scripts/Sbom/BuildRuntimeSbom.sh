set -euo pipefail

uv export --frozen --no-dev --no-emit-project --no-hashes \
  --output-file "${RUNNER_TEMP}/RuntimeRequirements.txt"
uv run --no-sync cyclonedx-py requirements "${RUNNER_TEMP}/RuntimeRequirements.txt" \
  --output-file "${RUNNER_TEMP}/Kit.cdx.json" --of JSON --sv 1.6 \
  --output-reproducible --mc-type application
