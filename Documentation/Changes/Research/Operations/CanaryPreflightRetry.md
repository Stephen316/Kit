# Canary preflight retry

Each canary invocation creates a distinct retained CanaryHostState-* directory under the stage while it holds custody. After memory refusal, rerun the canary when the measured reserve permits. Existing native output still requires operator review.

An isolated operator fixture exercised memory refusal, successful retry with a substitute batch runner, and refusal to overwrite the fixed output. It checked the accepted host hash and the first attempt's retained files. Native comparison remains pending.
