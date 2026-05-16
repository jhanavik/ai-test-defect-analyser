"""
AI Test Defect Analyser
=======================
Combines Selenium/Playwright automated test execution with an LLM API
to automatically classify, summarise, and predict software defects.



import json
import os
import datetime
from dataclasses import dataclass, field, asdict
from typing import Optional
import anthropic


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class TestResult:
    test_name: str
    status: str           # "PASS" | "FAIL" | "ERROR"
    duration_ms: int
    error_message: Optional[str] = None
    stack_trace: Optional[str] = None
    screenshot_path: Optional[str] = None
    url: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.datetime.now().isoformat())


@dataclass
class Defect:
    test_name: str
    severity: str         # "CRITICAL" | "HIGH" | "MEDIUM" | "LOW"
    defect_type: str      # e.g. "UI", "API", "Data", "Performance", "Auth"
    summary: str
    root_cause_hypothesis: str
    recommended_action: str
    confidence: float     # 0.0 – 1.0
    raw_error: Optional[str] = None


# ---------------------------------------------------------------------------
# LLM-powered analysis
# ---------------------------------------------------------------------------

class DefectAnalyser:
    """Uses the Anthropic Claude API to analyse test failures."""

    def __init__(self, model: str = "claude-opus-4-5"):
        self.client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self.model = model

    def analyse(self, result: TestResult) -> Defect:
        """Send a failed test result to Claude and return a structured Defect."""

        prompt = f"""You are an expert QA engineer analysing a software test failure.

Test name: {result.test_name}
Status: {result.status}
Duration: {result.duration_ms} ms
URL under test: {result.url or 'N/A'}
Error message: {result.error_message or 'N/A'}
Stack trace:
{result.stack_trace or 'N/A'}

Respond ONLY with a valid JSON object (no markdown, no extra text) with these exact keys:
{{
  "severity": "<CRITICAL|HIGH|MEDIUM|LOW>",
  "defect_type": "<UI|API|Data|Performance|Auth|Integration|Other>",
  "summary": "<one sentence summary of the defect>",
  "root_cause_hypothesis": "<likely root cause in 1-2 sentences>",
  "recommended_action": "<what the developer should investigate or fix>",
  "confidence": <float 0.0-1.0>
}}"""

        message = self.client.messages.create(
            model=self.model,
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}]
        )

        raw = message.content[0].text.strip()
        data = json.loads(raw)

        return Defect(
            test_name=result.test_name,
            raw_error=result.error_message,
            **data
        )

    def predict_risk_areas(self, history: list[dict]) -> list[dict]:
        """
        Given historical defect data, predict which test areas are most
        likely to fail in the next run.

        history: list of dicts with keys test_name, defect_type, severity, timestamp
        """
        if not history:
            return []

        prompt = f"""You are a QA risk analyst. Below is historical defect data from past test runs.
Identify which test areas are highest risk for the NEXT run and explain why.

History (JSON):
{json.dumps(history, indent=2)}

Respond ONLY with a JSON array of objects, no markdown:
[
  {{
    "area": "<test area or module name>",
    "risk_level": "<HIGH|MEDIUM|LOW>",
    "reason": "<brief explanation>",
    "suggested_focus": "<what to watch closely>"
  }}
]"""

        message = self.client.messages.create(
            model=self.model,
            max_tokens=768,
            messages=[{"role": "user", "content": prompt}]
        )

        return json.loads(message.content[0].text.strip())

    def generate_report(self, defects: list[Defect], run_meta: dict) -> str:
        """Generate a human-readable Markdown defect report using Claude."""

        defect_data = [asdict(d) for d in defects]

        prompt = f"""You are a senior QA lead writing a defect summary report for developers and stakeholders.

Test run metadata:
{json.dumps(run_meta, indent=2)}

Defects found:
{json.dumps(defect_data, indent=2)}

Write a clear, professional Markdown report with:
1. Executive summary (2-3 sentences)
2. Defects by severity (table)
3. Top 3 priority fixes with rationale
4. Risk assessment for production release

Use Markdown formatting."""

        message = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )

        return message.content[0].text


# ---------------------------------------------------------------------------
# Selenium runner
# ---------------------------------------------------------------------------

class SeleniumRunner:
    """Runs a suite of Selenium test functions and collects TestResult objects."""

    def __init__(self, headless: bool = True):
        self.headless = headless

    def run_suite(self, test_cases: list[dict]) -> list[TestResult]:
        """
        test_cases: list of dicts with keys:
          - name (str)
          - url  (str)
          - steps (callable that accepts a WebDriver)
        """
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        import time

        options = Options()
        if self.headless:
            options.add_argument("--headless")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")

        results = []

        for tc in test_cases:
            driver = webdriver.Chrome(options=options)
            start = time.time()
            try:
                driver.get(tc["url"])
                tc["steps"](driver)
                duration = int((time.time() - start) * 1000)
                results.append(TestResult(
                    test_name=tc["name"],
                    status="PASS",
                    duration_ms=duration,
                    url=tc["url"]
                ))
            except Exception as e:
                duration = int((time.time() - start) * 1000)
                import traceback
                results.append(TestResult(
                    test_name=tc["name"],
                    status="FAIL",
                    duration_ms=duration,
                    error_message=str(e),
                    stack_trace=traceback.format_exc(),
                    url=tc["url"]
                ))
            finally:
                driver.quit()

        return results


# ---------------------------------------------------------------------------
# Playwright runner
# ---------------------------------------------------------------------------

class PlaywrightRunner:
    """Runs a suite of Playwright test functions and collects TestResult objects."""

    def run_suite(self, test_cases: list[dict]) -> list[TestResult]:
        """
        test_cases: list of dicts with keys:
          - name (str)
          - url  (str)
          - steps (callable that accepts a Playwright Page)
        """
        from playwright.sync_api import sync_playwright
        import time
        import traceback

        results = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            for tc in test_cases:
                page = browser.new_page()
                start = time.time()
                try:
                    page.goto(tc["url"])
                    tc["steps"](page)
                    duration = int((time.time() - start) * 1000)
                    results.append(TestResult(
                        test_name=tc["name"],
                        status="PASS",
                        duration_ms=duration,
                        url=tc["url"]
                    ))
                except Exception as e:
                    duration = int((time.time() - start) * 1000)
                    results.append(TestResult(
                        test_name=tc["name"],
                        status="FAIL",
                        duration_ms=duration,
                        error_message=str(e),
                        stack_trace=traceback.format_exc(),
                        url=tc["url"]
                    ))
                finally:
                    page.close()
            browser.close()

        return results


# ---------------------------------------------------------------------------
# Pipeline orchestrator
# ---------------------------------------------------------------------------

class DefectPipeline:
    """
    End-to-end pipeline:
      1. Run tests (Selenium or Playwright)
      2. Analyse failures with Claude
      3. Predict risk areas
      4. Generate Markdown report
    """

    def __init__(self, runner="playwright"):
        self.analyser = DefectAnalyser()
        self.runner = PlaywrightRunner() if runner == "playwright" else SeleniumRunner()

    def run(self, test_cases: list[dict], output_dir: str = "reports") -> str:
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

        print(f"\n🚀 Running {len(test_cases)} test(s)...\n")
        results = self.runner.run_suite(test_cases)

        passed = [r for r in results if r.status == "PASS"]
        failed = [r for r in results if r.status != "PASS"]

        print(f"✅ Passed: {len(passed)}  ❌ Failed: {len(failed)}\n")

        defects = []
        for r in failed:
            print(f"🔍 Analysing failure: {r.test_name}")
            defect = self.analyser.analyse(r)
            defects.append(defect)
            print(f"   Severity: {defect.severity} | Type: {defect.defect_type} | Confidence: {defect.confidence:.0%}")

        # Predict risk areas from current defects
        history = [
            {"test_name": d.test_name, "defect_type": d.defect_type,
             "severity": d.severity, "timestamp": datetime.datetime.now().isoformat()}
            for d in defects
        ]
        risk_areas = self.analyser.predict_risk_areas(history)

        run_meta = {
            "timestamp": timestamp,
            "total_tests": len(results),
            "passed": len(passed),
            "failed": len(failed),
            "risk_areas": risk_areas
        }

        # Generate Markdown report
        print("\n📝 Generating AI report...")
        report_md = self.analyser.generate_report(defects, run_meta)

        report_path = os.path.join(output_dir, f"defect_report_{timestamp}.md")
        with open(report_path, "w") as f:
            f.write(report_md)

        # Save raw JSON results
        json_path = os.path.join(output_dir, f"results_{timestamp}.json")
        with open(json_path, "w") as f:
            json.dump({
                "meta": run_meta,
                "defects": [asdict(d) for d in defects]
            }, f, indent=2)

        print(f"\n✅ Report saved: {report_path}")
        print(f"📊 JSON saved:   {json_path}\n")
        return report_path
