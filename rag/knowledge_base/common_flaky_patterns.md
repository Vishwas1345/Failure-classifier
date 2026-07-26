# Common Flaky Test Patterns in Playwright

This document outlines recurring, intermittent, and flaky test failure modes observed in our Playwright end-to-end testing suite, along with recommendations for resolution.

## 1. Timeout Errors Waiting for Selectors
* **Symptom**: `TimeoutError: waiting for selector "..." to be visible`
* **Root Cause**: The test script attempts to interact with an element before it has finished rendering. Often caused by dynamic page loading, AJAX requests, or animation delay.
* **Flaky Nature**: This is highly timing-dependent. On fast local environments, the element renders quickly, but in slower CI containers, it hits the timeout threshold (e.g. 5000ms).
* **Fix**: Use explicit, robust web-first assertions or wait for network idle before taking action. Avoid arbitrary `page.waitForTimeout(1000)` calls.

## 2. Click Intercepted / Element Obscured
* **Symptom**: `Error: locator.click: Target closed` or elements not being clickable.
* **Root Cause**: A temporary modal backdrop, loader spinner, or toast notification is covering the target element when the click is fired.
* **Flaky Nature**: If the spinner vanishes slightly slower on a specific CI run, the click fails.
* **Fix**: Wait for the loader spinner to be hidden: `await expect(page.locator('.loading-spinner')).toBeHidden()`.

## 3. Asynchronous Race Conditions
* **Symptom**: Intermittent assertion failures where a value is checking database updates or UI updates right before the async call completes.
* **Root Cause**: The test checks state before the server has processed the action.
* **Fix**: Ensure proper async await chains. Wait for specific API network responses using `page.waitForResponse(...)`.
