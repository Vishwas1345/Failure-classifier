# Playwright Docs Notes: Actionability & Timeouts

This document contains key Playwright reference details for diagnosing E2E failures.

## 1. Playwright Auto-Waiting
Playwright performs actionability checks on elements before performing actions (like `click()`, `fill()`, `check()`). The element must pass the following checks:
* **Attached**: The element must be attached to the DOM.
* **Visible**: Must be visible, i.e., non-zero width and height, and not hidden.
* **Stable**: Animations should have finished (no layout shifts).
* **Enabled**: Not disabled.
* **Receives Events**: Must not be obscured by other elements.

If any check fails within the `actionTimeout` (default 30s), Playwright throws a `TimeoutError`.

## 2. Timeout Configurations
* **Test Timeout**: The max duration of a single test function (typically 30,000ms).
* **Navigation Timeout**: Used in `page.goto(url)` or `page.waitForNavigation()`. Defaults to 30,000ms.
* **Expect Timeout**: Timeout for assertions like `expect(locator).toBeVisible()`. Defaults to 5,000ms.

## 3. Worker and Browser Failures
* `Error: Browser closed.` occurs when the underlying browser binary crashes or is killed by the OS (often due to Out-Of-Memory in docker containers).
* `Error: Page crashed!` means the browser tab crashed. This is commonly an infrastructure or system memory issue rather than a test code issue.
