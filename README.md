# AI Test Defect Analyser

An end-to-end automated testing pipeline that combines **Selenium / Playwright** test execution with the **Anthropic Claude LLM API** to automatically classify, summarise, and predict software defects.

Built by [Jhanavi]

\---

## What it does

|Feature|Description|
|-|-|
|🤖 **Defect Classification**|Claude analyses each test failure and assigns severity (CRITICAL / HIGH / MEDIUM / LOW) and type (UI, API, Data, Auth, etc.)|
|📝 **AI Report Generation**|Produces a professional Markdown defect report with executive summary, priority fixes, and release risk assessment|
|🔮 **Failure Prediction**|Analyses defect history to predict which test areas are most likely to fail next run|
|⚙️ **Dual Runner Support**|Works with both Playwright and Selenium — swap with a single parameter|

\---

## Architecture

```
Test Cases (Python)
      │
      ▼
┌─────────────────┐
│  Playwright  OR │  ← runs your test steps, captures errors \& stack traces
│  Selenium Runner│
└────────┬────────┘
         │  TestResult objects (PASS / FAIL)
         ▼
┌─────────────────┐
│  DefectAnalyser │  ← sends failures to Claude API
│  (Claude LLM)   │
└────────┬────────┘
         │  Defect objects (severity, type, root cause, recommendation)
         ▼
┌─────────────────┐
│  Risk Predictor │  ← Claude analyses history, flags risky areas
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Report Generator│  ← Claude writes a Markdown report
└────────┬────────┘
         │
         ▼
  reports/defect\_report\_<timestamp>.md
  reports/results\_<timestamp>.json
```

\---

## Quick Start

### 1\. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2\. Set your Anthropic API key

```bash
export ANTHROPIC\_API\_KEY=your\_key\_here
```

Get a free key at [console.anthropic.com](https://console.anthropic.com)

### 3\. Run the demo

```bash
python example\_run.py
```

This runs 3 sample tests (one intentional failure), analyses the defect with Claude, and saves a Markdown report in `reports/`.

\---

## Sample Output

```
🚀 Running 3 test(s)...

✅ Passed: 2  ❌ Failed: 1

🔍 Analysing failure: Broken element detection (demo failure)
   Severity: MEDIUM | Type: UI | Confidence: 92%

📝 Generating AI report...

✅ Report saved: reports/defect\_report\_20240915\_143022.md
📊 JSON saved:   reports/results\_20240915\_143022.json
```

### Sample report excerpt

> \*\*Executive Summary:\*\* One test failure was detected in the UI layer. The missing element `#nonexistent-element` suggests either a DOM change or incorrect selector. Release risk is LOW given only one non-critical failure.

\---

## Writing Your Own Tests

In `example\_run.py`, add entries to `TEST\_CASES`:

```python
def my\_test(page):          # receives a Playwright Page
    page.click("#submit")
    assert page.url == "https://myapp.com/success"

TEST\_CASES = \[
    {
        "name": "Submit form redirects correctly",
        "url": "https://myapp.com/form",
        "steps": my\_test
    }
]
```

To use Selenium instead:

```python
pipeline = DefectPipeline(runner="selenium")   # default is "playwright"
```

Your `steps` function then receives a Selenium `WebDriver` instead of a Playwright `Page`.

\---

## Tech Stack

* **Python 3.11+**
* **Playwright** — headless browser automation
* **Selenium WebDriver** — alternative browser runner
* **Anthropic Claude API** — LLM-powered defect analysis, classification \& reporting

\---

## License

MIT

