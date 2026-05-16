"""
example_run.py
--------------
Demo showing how to use the AI Test Defect Analyser pipeline.
Replace the test_cases with your actual test steps.
"""

from analyser import DefectPipeline


# ---------------------------------------------------------------------------
# Define your test cases
# ---------------------------------------------------------------------------
# Each test case needs:
#   - name:  human-readable test name
#   - url:   starting URL for the test
#   - steps: a function that receives a Playwright Page (or Selenium WebDriver)
#            and raises an exception if the test should fail

def check_login_page(page):
    """Example: verify login form elements exist."""
    page.wait_for_selector("input[type='email']", timeout=5000)
    page.wait_for_selector("input[type='password']", timeout=5000)
    page.wait_for_selector("button[type='submit']", timeout=5000)


def check_homepage_title(page):
    """Example: verify page title contains expected text."""
    title = page.title()
    assert "Example" in title, f"Unexpected title: {title}"


def check_broken_link(page):
    """Example: intentionally broken test to demo defect analysis."""
    page.wait_for_selector("#nonexistent-element", timeout=3000)


TEST_CASES = [
    {
        "name": "Login page elements present",
        "url": "https://example.com/login",
        "steps": check_login_page
    },
    {
        "name": "Homepage title check",
        "url": "https://example.com",
        "steps": check_homepage_title
    },
    {
        "name": "Broken element detection (demo failure)",
        "url": "https://example.com",
        "steps": check_broken_link
    },
]


# ---------------------------------------------------------------------------
# Run the pipeline
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    pipeline = DefectPipeline(runner="playwright")
    report_path = pipeline.run(TEST_CASES, output_dir="reports")
    print(f"Done! Open your report at: {report_path}")
