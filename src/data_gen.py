#!/usr/bin/env python3
import argparse
import csv
import os
import random

# Seed for reproducibility
random.seed(42)

TEST_NAMES = [
    "login_flow_test",
    "checkout_payment_test",
    "user_profile_edit_test",
    "search_results_filtering_test",
    "signup_verification_test",
    "api_endpoint_latency_test",
    "dashboard_widget_loading_test",
    "export_pdf_report_test",
    "add_to_cart_test",
    "navigation_sidebar_test"
]

TEST_FILES = {
    "login_flow_test": "login.spec.js",
    "checkout_payment_test": "checkout.spec.js",
    "user_profile_edit_test": "profile.spec.js",
    "search_results_filtering_test": "search.spec.js",
    "signup_verification_test": "signup.spec.js",
    "api_endpoint_latency_test": "api.spec.js",
    "dashboard_widget_loading_test": "dashboard.spec.js",
    "export_pdf_report_test": "reports.spec.js",
    "add_to_cart_test": "cart.spec.js",
    "navigation_sidebar_test": "navigation.spec.js"
}

def generate_flaky(id_val):
    test_name = random.choice(TEST_NAMES)
    test_file = TEST_FILES[test_name]
    line = random.randint(10, 150)
    col = random.randint(5, 50)
    
    selectors = [
        "button#submit", 
        "div.modal-content", 
        "input[name='search']", 
        ".loading-spinner", 
        "li.result-item:first-child", 
        "span.cart-count",
        "a[href='/settings']",
        "iframe#payment-gateway"
    ]
    selector = random.choice(selectors)
    
    patterns = [
        (
            f"TimeoutError: waiting for selector \"{selector}\" to be visible",
            f"    at Page.waitForSelector (playwright-core/lib/server/frames.js:619:9)\n    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        ),
        (
            f"TimeoutError: waiting for element to be visible, enabled and stable",
            f"    at Frame.click (playwright-core/lib/server/frames.js:1014:23)\n    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        ),
        (
            "Error: locator.click: Target closed",
            f"    at Frame.click (playwright-core/lib/server/frames.js:988:14)\n    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        ),
        (
            "Error: locator.fill: Frame navigated while waiting for locator",
            f"    at Frame.fill (playwright-core/lib/server/frames.js:842:19)\n    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        )
    ]
    
    error_message, stack_trace = random.choice(patterns)
    retry_count = random.choices([1, 2, 3], weights=[0.6, 0.3, 0.1])[0]
    duration_ms = random.randint(5000, 25000)
    
    return {
        "id": id_val,
        "test_name": test_name,
        "error_message": error_message,
        "stack_trace_snippet": stack_trace,
        "retry_count": retry_count,
        "duration_ms": duration_ms,
        "label": "flaky"
    }

def generate_real_bug(id_val):
    test_name = random.choice(TEST_NAMES)
    test_file = TEST_FILES[test_name]
    line = random.randint(10, 150)
    col = random.randint(5, 50)
    
    properties = ["id", "user", "email", "payment_method", "total_price", "items", "status", "role"]
    prop = random.choice(properties)
    
    expected_vals = ["200", "true", "Success", "/dashboard", "$150.00", "admin", "active"]
    actual_vals = ["500", "false", "Error: Internal Server Error", "/login", "$150", "undefined", "null", "pending"]
    
    expected = random.choice(expected_vals)
    actual = random.choice(actual_vals)
    while actual == expected:
        actual = random.choice(actual_vals)
        
    status_codes = [400, 401, 403, 404, 500, 502, 503]
    status_code = random.choice(status_codes)
    
    patterns = [
        (
            f"AssertionError: expect(received).toBe(expected) \n\nExpected: {expected}\nReceived: {actual}",
            f"    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        ),
        (
            f"AssertionError: Page title should be '{expected}' but was '{actual}'",
            f"    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        ),
        (
            f"Error: Request failed with status code {status_code} (expected 200)",
            f"    at ApiClient.fetchData (c:\\Projects\\App\\src\\api.js:85:12)\n    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        ),
        (
            f"TypeError: Cannot read properties of undefined (reading '{prop}')",
            f"    at Dashboard.render (c:\\Projects\\App\\src\\dashboard.js:124:32)\n    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        )
    ]
    
    error_message, stack_trace = random.choice(patterns)
    retry_count = random.choices([0, 1], weights=[0.95, 0.05])[0]
    duration_ms = random.randint(500, 8000)
    
    return {
        "id": id_val,
        "test_name": test_name,
        "error_message": error_message,
        "stack_trace_snippet": stack_trace,
        "retry_count": retry_count,
        "duration_ms": duration_ms,
        "label": "real_bug"
    }

def generate_environment(id_val):
    test_name = random.choice(TEST_NAMES)
    test_file = TEST_FILES[test_name]
    line = random.randint(10, 150)
    col = random.randint(5, 50)
    
    domains = ["db.internal.net", "api.staging.company.com", "auth.services.local", "redis.cache.internal"]
    ips = ["10.0.1.45:5432", "10.190.2.11:8080", "192.168.1.100:6379"]
    domain = random.choice(domains)
    ip = random.choice(ips)
    
    patterns = [
        (
            f"Error: connect ECONNREFUSED {ip}",
            "    at TCPConnectWrap.afterConnect [as oncomplete] (node:net:1157:16)"
        ),
        (
            f"Error: getaddrinfo ENOTFOUND {domain}",
            "    at GetAddrInfoReqWrap.onlookup [as oncomplete] (node:dns:71:26)"
        ),
        (
            "Error: Browser closed.",
            "    at BrowserRunner.kill (playwright-core/lib/server/browserRunner.js:123:11)"
        ),
        (
            "Error: Page crashed!",
            "    at Page._onFrameDetached (playwright-core/lib/server/page.js:210:9)"
        ),
        (
            "Error: Authorization token expired. Received 401 Unauthorized from identity provider.",
            "    at AuthProvider.getValidToken (c:\\Projects\\App\\src\\auth.js:45:19)"
        ),
        (
            "TimeoutError: page.goto: Timeout 30000ms exceeded.",
            f"    at Page.goto (playwright-core/lib/server/frames.js:520:12)\n    at c:\\Projects\\App\\tests\\{test_file}:{line}:{col}"
        )
    ]
    
    error_message, stack_trace = random.choice(patterns)
    retry_count = random.choices([0, 1, 2, 3], weights=[0.7, 0.15, 0.1, 0.05])[0]
    duration_ms = random.randint(8000, 30000)
    
    return {
        "id": id_val,
        "test_name": test_name,
        "error_message": error_message,
        "stack_trace_snippet": stack_trace,
        "retry_count": retry_count,
        "duration_ms": duration_ms,
        "label": "environment"
    }

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic Playwright failure logs.")
    parser.add_argument("--count", type=int, default=80, help="Total number of records to generate (default: 80)")
    args = parser.parse_args()
    
    count = args.count
    if count < 1:
        print("Count must be at least 1.")
        return
    
    # Calculate sizes for each label to keep them roughly even
    base_size = count // 3
    remaining = count % 3
    
    labels = ["flaky"] * base_size + ["real_bug"] * base_size + ["environment"] * base_size
    label_choices = ["flaky", "real_bug", "environment"]
    for i in range(remaining):
        labels.append(label_choices[i])
        
    # Shuffle labels list to randomize generation order
    random.shuffle(labels)
    
    records = []
    for idx, label in enumerate(labels, start=1):
        if label == "flaky":
            record = generate_flaky(idx)
        elif label == "real_bug":
            record = generate_real_bug(idx)
        else:
            record = generate_environment(idx)
        records.append(record)
        
    # Ensure directory exists
    output_dir = os.path.join("data", "labeled")
    os.makedirs(output_dir, exist_ok=True)
    
    output_file = os.path.join(output_dir, "failures.csv")
    
    fieldnames = ["id", "test_name", "error_message", "stack_trace_snippet", "retry_count", "duration_ms", "label"]
    
    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)
        
    # Counts summary
    counts = {"flaky": 0, "real_bug": 0, "environment": 0}
    for record in records:
        counts[record["label"]] += 1
        
    print(f"Successfully generated {len(records)} failure records and saved to {output_file}")
    print("\nSummary of records by label:")
    for label, num in counts.items():
        print(f"  - {label}: {num}")

if __name__ == "__main__":
    main()
