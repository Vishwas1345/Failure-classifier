# Resolved CI/CD Infrastructure Incidents Log

A log of known environment/infrastructure failures and their root causes to aid in E2E troubleshooting.

## Incident ENV-01: DNS Resolution Failures in Staging
* **Error message**: `Error: getaddrinfo ENOTFOUND api.staging.company.com` or `db.internal.net`
* **Root Cause**: The staging DNS resolver experienced intermittent packet drops under load, causing lookup failures for internal endpoints.
* **Resolution**: Reconfigured the runner container DNS server configuration to point to a secondary DNS server and added auto-retries for critical lookup calls.

## Incident ENV-02: DB Connection Limits (ECONNREFUSED)
* **Error message**: `Error: connect ECONNREFUSED 10.0.1.45:5432` or similar IP addresses.
* **Root Cause**: Staging database reached maximum client connection pools because parallel test runners did not close DB pools properly.
* **Resolution**: Ensure all tests tear down connections properly in the `afterAll` hook, and increased `max_connections` on the staging PostgreSQL instance.

## Incident ENV-03: OAuth Token Expiration
* **Error message**: `Error: Authorization token expired. Received 401 Unauthorized...`
* **Root Cause**: Auth token expires after 1 hour, but some long-running test suites reuse the token obtained at the start of execution.
* **Resolution**: Re-authenticate and fetch a fresh token dynamically in the `beforeEach` hook if the token is older than 45 minutes.

## Incident ENV-04: Docker Runner Memory Exhaustion
* **Error message**: `Error: Browser closed.` or `Error: Page crashed!`
* **Root Cause**: CI containers were running on instances with 2GB RAM. Playwright browser workers exceeded memory limits, prompting the OS to kill the browser process (OOM Killer).
* **Resolution**: Upgraded CI runner instances to 4GB RAM and configured Playwright with `--disable-dev-shm-usage`.
